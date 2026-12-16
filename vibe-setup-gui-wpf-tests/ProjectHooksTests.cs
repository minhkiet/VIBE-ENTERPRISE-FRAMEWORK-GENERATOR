using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using CursorSetupWpf.Services;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace CursorSetupWpf.Tests;

[TestClass]
public class ProjectHooksTests
{
    [TestMethod]
    public void ConfigureProjectHooks_CreatesCursorHooksJsonWithTelemetryEvents()
    {
        using var fixture = new TemporaryProject();

        var result = ProjectHooksService.ConfigureProjectHooks(fixture.Root);

        Assert.IsTrue(result.Success, result.Message);
        Assert.IsTrue(result.Changed);
        Assert.AreEqual(Path.Combine(fixture.Root, ".cursor", "hooks.json"), result.ConfigPath);
        Assert.IsTrue(File.Exists(result.ConfigPath));

        using var doc = JsonDocument.Parse(File.ReadAllText(result.ConfigPath));
        Assert.AreEqual(1, doc.RootElement.GetProperty("version").GetInt32());

        var hooks = doc.RootElement.GetProperty("hooks");
        AssertHasCommand(hooks, "afterAgentResponse", ProjectHooksService.CursorEventCommand);
        AssertHasCommand(hooks, "preCompact", ProjectHooksService.CursorEventCommand);

        var status = ProjectHooksService.CheckProjectHooksStatus(fixture.Root);
        Assert.IsTrue(status.IsConfigured);
        Assert.IsTrue(status.HasAfterAgentResponse);
        Assert.IsTrue(status.HasPreCompact);
    }

    [TestMethod]
    public void ConfigureProjectHooks_AcceptsDotCursorPathDirectly()
    {
        using var fixture = new TemporaryProject();
        string dotCursor = Path.Combine(fixture.Root, ".cursor");
        Directory.CreateDirectory(dotCursor);

        var result = ProjectHooksService.ConfigureProjectHooks(dotCursor);

        Assert.IsTrue(result.Success, result.Message);
        Assert.AreEqual(Path.Combine(dotCursor, "hooks.json"), result.ConfigPath);
        Assert.AreEqual(fixture.Root, result.ProjectPath);
    }

    [TestMethod]
    public void ConfigureProjectHooks_PreservesExistingHooksAndIsIdempotent()
    {
        using var fixture = new TemporaryProject();
        string dotCursor = Path.Combine(fixture.Root, ".cursor");
        Directory.CreateDirectory(dotCursor);
        string hooksPath = Path.Combine(dotCursor, "hooks.json");

        File.WriteAllText(hooksPath, """
            {
              "version": 1,
              "hooks": {
                "sessionStart": [
                  { "command": "./agent-hooks/session-start.sh" }
                ],
                "afterAgentResponse": [
                  { "command": "echo custom-hook" }
                ]
              }
            }
            """);

        var first = ProjectHooksService.ConfigureProjectHooks(fixture.Root);
        Assert.IsTrue(first.Success, first.Message);
        Assert.IsTrue(first.Changed);

        var second = ProjectHooksService.ConfigureProjectHooks(fixture.Root);
        Assert.IsTrue(second.Success, second.Message);
        Assert.IsFalse(second.Changed, "Second run should be a no-op when hooks are already configured.");

        using var doc = JsonDocument.Parse(File.ReadAllText(hooksPath));
        var hooks = doc.RootElement.GetProperty("hooks");

        AssertHasCommand(hooks, "sessionStart", "./agent-hooks/session-start.sh");
        AssertHasCommand(hooks, "afterAgentResponse", "echo custom-hook");
        AssertHasCommand(hooks, "afterAgentResponse", ProjectHooksService.CursorEventCommand);
        Assert.AreEqual(2, hooks.GetProperty("afterAgentResponse").GetArrayLength());
        Assert.AreEqual(1, hooks.GetProperty("preCompact").GetArrayLength());
    }

    [TestMethod]
    public void ConfigureProjectHooks_RecoversFromMalformedJson()
    {
        using var fixture = new TemporaryProject();
        string dotCursor = Path.Combine(fixture.Root, ".cursor");
        Directory.CreateDirectory(dotCursor);
        string hooksPath = Path.Combine(dotCursor, "hooks.json");
        File.WriteAllText(hooksPath, "{ not valid json");

        var result = ProjectHooksService.ConfigureProjectHooks(fixture.Root);

        Assert.IsTrue(result.Success, result.Message);
        Assert.IsTrue(result.Changed);
        Assert.IsTrue(ProjectHooksService.CheckProjectHooksStatus(fixture.Root).IsConfigured);
    }

    [TestMethod]
    public void CheckProjectHooksStatus_DetectsMissingAndPartialConfigs()
    {
        using var fixture = new TemporaryProject();
        var missing = ProjectHooksService.CheckProjectHooksStatus(fixture.Root);
        Assert.IsFalse(missing.Exists);
        Assert.IsFalse(missing.IsConfigured);

        string dotCursor = Path.Combine(fixture.Root, ".cursor");
        Directory.CreateDirectory(dotCursor);
        File.WriteAllText(Path.Combine(dotCursor, "hooks.json"), """
            {
              "version": 1,
              "hooks": {
                "afterAgentResponse": [{ "command": "vibe-framework cursor-event" }]
              }
            }
            """);

        var partial = ProjectHooksService.CheckProjectHooksStatus(fixture.Root);
        Assert.IsTrue(partial.Exists);
        Assert.IsTrue(partial.HasAfterAgentResponse);
        Assert.IsFalse(partial.HasPreCompact);
        Assert.IsFalse(partial.IsConfigured);
    }

    [TestMethod]
    public void ConfigureProjects_ConfiguresMultipleWorkspaces()
    {
        using var projectA = new TemporaryProject();
        using var projectB = new TemporaryProject();

        var results = ProjectHooksService.ConfigureProjects(new[] { projectA.Root, projectB.Root });

        Assert.AreEqual(2, results.Count);
        Assert.IsTrue(results.All(r => r.Success));
        Assert.IsTrue(ProjectHooksService.CheckProjectHooksStatus(projectA.Root).IsConfigured);
        Assert.IsTrue(ProjectHooksService.CheckProjectHooksStatus(projectB.Root).IsConfigured);
    }

    [TestMethod]
    public async Task SyncHooksConfigAsync_ForProjectWorkspace_WritesProjectHooksJson()
    {
        using var fixture = new TemporaryProject();
        var installer = new Installer();

        var (success, message) = await installer.SyncHooksConfigAsync(fixture.Root, TargetAgent.Cursor);

        Assert.IsTrue(success, message);
        var status = ProjectHooksService.CheckProjectHooksStatus(fixture.Root);
        Assert.IsTrue(status.IsConfigured, "Project-level .cursor/hooks.json should be configured when installing into a project.");
    }

    [TestMethod]
    public void FindVibeFrameworkPackageDir_FindsPackagedPyprojectToml()
    {
        using var fixture = new TemporaryProject();
        string pkgDir = Path.Combine(fixture.Root, "vibe_framework");
        Directory.CreateDirectory(pkgDir);
        File.WriteAllText(Path.Combine(pkgDir, "pyproject.toml"), "[project]\nname = \"vibe-framework\"\n");

        string? found = ProjectHooksService.FindVibeFrameworkPackageDir(fixture.Root);

        Assert.AreEqual(pkgDir, found);
    }

    private static void AssertHasCommand(JsonElement hooks, string eventName, string expectedCommand)
    {
        Assert.IsTrue(hooks.TryGetProperty(eventName, out var arr), $"Missing hook event: {eventName}");
        Assert.AreEqual(JsonValueKind.Array, arr.ValueKind);
        bool found = arr.EnumerateArray().Any(item =>
            item.ValueKind == JsonValueKind.Object &&
            item.TryGetProperty("command", out var cmd) &&
            string.Equals(cmd.GetString(), expectedCommand, StringComparison.OrdinalIgnoreCase));
        Assert.IsTrue(found, $"Expected command '{expectedCommand}' under hook '{eventName}'.");
    }

    private sealed class TemporaryProject : IDisposable
    {
        private readonly DirectoryInfo _dir = Directory.CreateTempSubdirectory("vibe-hooks-test-");
        public string Root => _dir.FullName;
        public void Dispose() => _dir.Delete(recursive: true);
    }
}
