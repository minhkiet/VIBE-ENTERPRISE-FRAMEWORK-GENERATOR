using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading.Tasks;
using CursorSetupWpf.Models;
using CursorSetupWpf.Services;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace CursorSetupWpf.Tests;

[TestClass]
public class InstallerWorkflowTests
{
    [TestMethod]
    public void CursorRoot_UsesWholePathSegments()
    {
        string workspace = Path.GetFullPath("project.cursor");
        string cursorRoot = Path.Combine(workspace, ".cursor");
        Assert.AreEqual(cursorRoot, Installer.GetAgentRoot(TargetAgent.Cursor, workspace));
        Assert.AreEqual(cursorRoot, Installer.GetAgentRoot(TargetAgent.Cursor, cursorRoot + Path.DirectorySeparatorChar));
    }

    [TestMethod]
    public void ResolveCategoryTargets_AcceptsExplicitCursorRoot()
    {
        string cursorRoot = Path.GetFullPath(Path.Combine("workspace", ".cursor"));
        CollectionAssert.AreEqual(new[] { cursorRoot },
            Installer.ResolveCategoryTargets(Installer.GetAgentConfig(TargetAgent.Cursor)!, cursorRoot, "AGENTS.md", false));
        CollectionAssert.AreEqual(new[] { Path.Combine(cursorRoot, "skills") },
            Installer.ResolveCategoryTargets(Installer.GetAgentConfig(TargetAgent.Cursor)!, cursorRoot, "skills", true));
    }

    [TestMethod]
    public async Task BackupWorkspace_OnlyArchivesCursorAndRestoresMatchingFiles()
    {
        using var fixture = new TemporaryWorkspace();
        string tracked = Path.Combine(fixture.CursorRoot, "rules.txt");
        File.WriteAllText(tracked, "snapshot");
        File.WriteAllText(Path.Combine(fixture.Path, "project.txt"), "workspace data");
        var backup = new BackupService();
        var snapshot = await backup.CreateBackupAsync(fixture.Path, fixture.Backups);
        using (var archive = ZipFile.OpenRead(snapshot.Path))
            CollectionAssert.AreEqual(new[] { ".cursor/rules.txt" }, archive.Entries.Select(entry => entry.FullName.Replace('\\', '/')).ToArray());

        File.WriteAllText(tracked, "changed");
        string added = Path.Combine(fixture.CursorRoot, "added.txt");
        File.WriteAllText(added, "keep");
        Assert.IsTrue(await backup.RestoreBackupAsync(snapshot, fixture.Path));
        Assert.AreEqual("snapshot", File.ReadAllText(tracked));
        Assert.AreEqual("keep", File.ReadAllText(added));
        Assert.AreEqual("workspace data", File.ReadAllText(Path.Combine(fixture.Path, "project.txt")));
    }

    [TestMethod]
    public async Task RestoreInvalidArchive_PreservesExistingFiles()
    {
        using var fixture = new TemporaryWorkspace();
        string current = Path.Combine(fixture.CursorRoot, "keep.txt");
        File.WriteAllText(current, "keep");
        string broken = Path.Combine(fixture.Backups, "broken.zip");
        File.WriteAllText(broken, "invalid zip");
        Assert.IsFalse(await new BackupService().RestoreBackupAsync(new BackupSnapshot { Path = broken }, fixture.CursorRoot));
        Assert.AreEqual("keep", File.ReadAllText(current));
    }

    [TestMethod]
    public async Task RestoreLegacyWorkspaceBackup_OnlyRestoresCursorFiles()
    {
        using var fixture = new TemporaryWorkspace();
        string zip = Path.Combine(fixture.Backups, "legacy.zip");
        using (var archive = ZipFile.Open(zip, ZipArchiveMode.Create))
        {
            archive.CreateEntry(".cursor/rules.txt");
            archive.CreateEntry("project.txt");
        }
        Assert.IsTrue(await new BackupService().RestoreBackupAsync(new BackupSnapshot { Path = zip }, fixture.Path));
        Assert.IsTrue(File.Exists(Path.Combine(fixture.CursorRoot, "rules.txt")));
        Assert.IsFalse(File.Exists(Path.Combine(fixture.Path, "project.txt")));
    }

    private sealed class TemporaryWorkspace : IDisposable
    {
        private readonly DirectoryInfo _root = Directory.CreateTempSubdirectory("vibe-test-");
        public string Path => System.IO.Path.Combine(_root.FullName, "workspace");
        public string CursorRoot => System.IO.Path.Combine(Path, ".cursor");
        public string Backups => System.IO.Path.Combine(_root.FullName, "backups");

        public TemporaryWorkspace()
        {
            Directory.CreateDirectory(CursorRoot);
            Directory.CreateDirectory(Backups);
        }

        public void Dispose() => _root.Delete(recursive: true);
    }
}
