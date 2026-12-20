using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading.Tasks;
using CursorSetupWpf.Models;
using CursorSetupWpf.Services;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace CursorSetupWpf.Tests;

[TestClass]
public class CleanInstallTests
{
    private string _tempRoot = "";

    [TestInitialize]
    public void Setup()
    {
        _tempRoot = Path.Combine(Path.GetTempPath(), $"vibe-clean-install-{Guid.NewGuid():N}");
        Directory.CreateDirectory(_tempRoot);
    }

    [TestCleanup]
    public void Cleanup()
    {
        try
        {
            if (Directory.Exists(_tempRoot))
                Directory.Delete(_tempRoot, recursive: true);
        }
        catch { /* ignore cleanup lock */ }
    }

    [TestMethod]
    public async Task CleanBeforeInstallAsync_BacksUpAndRemovesSelectedCategoryDirs()
    {
        string installBase = Path.Combine(_tempRoot, "profile");
        string backupDir = Path.Combine(_tempRoot, "backups");
        string oldSkillFile = Path.Combine(installBase, ".cursor", "skills", "legacy-skill", "SKILL.md");
        string oldRuleFile = Path.Combine(installBase, ".cursor", "rules", "old-rule.mdc");
        string keepMcpFile = Path.Combine(installBase, ".cursor", "mcp.json");

        Directory.CreateDirectory(Path.GetDirectoryName(oldSkillFile)!);
        Directory.CreateDirectory(Path.GetDirectoryName(oldRuleFile)!);
        await File.WriteAllTextAsync(oldSkillFile, "# legacy skill");
        await File.WriteAllTextAsync(oldRuleFile, "# old rule");
        await File.WriteAllTextAsync(keepMcpFile, "{\"mcpServers\":{}}");

        var installer = new Installer();
        var selections = new List<CategorySelection>
        {
            new() { Category = "skills", SelectedItems = new HashSet<string> { "ui_frontend-taste" } },
            new() { Category = "rules", SelectedItems = new HashSet<string> { "rule_skill-registry.mdc" } },
        };

        var (cleanedCount, backupPath) = await installer.CleanBeforeInstallAsync(
            TargetAgent.Cursor, installBase, selections, backupDir);

        Assert.AreEqual(2, cleanedCount);
        Assert.IsFalse(string.IsNullOrWhiteSpace(backupPath));
        Assert.IsTrue(File.Exists(backupPath!));

        // Verify removed category directories are gone while root mcp.json is untouched
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".cursor", "skills")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".cursor", "rules")));
        Assert.IsTrue(File.Exists(keepMcpFile));

        // Verify backup archive actually preserved the deleted files
        using var archive = ZipFile.OpenRead(backupPath!);
        var entries = archive.Entries.Select(e => e.FullName.Replace('\\', '/')).ToList();
        Assert.IsTrue(entries.Any(e => e.EndsWith("skills/legacy-skill/SKILL.md", StringComparison.OrdinalIgnoreCase)));
        Assert.IsTrue(entries.Any(e => e.EndsWith("rules/old-rule.mdc", StringComparison.OrdinalIgnoreCase)));
    }

    [TestMethod]
    public async Task CleanBeforeInstallAsync_NoExistingDirs_ReturnsZeroWithoutBackup()
    {
        string installBase = Path.Combine(_tempRoot, "fresh-profile");
        string backupDir = Path.Combine(_tempRoot, "backups");
        Directory.CreateDirectory(installBase);

        var installer = new Installer();
        var (cleanedCount, backupPath) = await installer.CleanBeforeInstallAsync(
            TargetAgent.Cursor, installBase, new List<CategorySelection>(), backupDir);

        Assert.AreEqual(0, cleanedCount);
        Assert.IsNull(backupPath);
    }

    [TestMethod]
    public async Task CleanBeforeInstallAsync_CleansMultipleAgentsIndependently()
    {
        string installBase = Path.Combine(_tempRoot, "multi-agent");
        string backupDir = Path.Combine(_tempRoot, "backups");
        string cursorLegacy = Path.Combine(installBase, ".cursor", "skills", "old-cursor", "SKILL.md");
        string codexLegacy = Path.Combine(installBase, ".codex", "skills", "old-codex", "SKILL.md");

        Directory.CreateDirectory(Path.GetDirectoryName(cursorLegacy)!);
        Directory.CreateDirectory(Path.GetDirectoryName(codexLegacy)!);
        await File.WriteAllTextAsync(cursorLegacy, "# old cursor");
        await File.WriteAllTextAsync(codexLegacy, "# old codex");

        var installer = new Installer();
        var selections = new List<CategorySelection>
        {
            new() { Category = "skills", SelectedItems = new HashSet<string> { "ui_frontend-taste" } },
        };

        var cursorResult = await installer.CleanBeforeInstallAsync(TargetAgent.Cursor, installBase, selections, backupDir);
        var codexResult = await installer.CleanBeforeInstallAsync(TargetAgent.Codex, installBase, selections, backupDir);

        Assert.AreEqual(1, cursorResult.CleanedCount);
        Assert.AreEqual(1, codexResult.CleanedCount);
        Assert.IsTrue(File.Exists(cursorResult.BackupPath!));
        Assert.IsTrue(File.Exists(codexResult.BackupPath!));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".cursor", "skills")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".codex", "skills")));
    }
}
