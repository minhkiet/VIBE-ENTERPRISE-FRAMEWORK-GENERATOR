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

    [TestMethod]
    public async Task UninstallForAgentAsync_BacksUpRemovesCategoryDirsAndManifest_LeavesUserConfig()
    {
        string installBase = Path.Combine(_tempRoot, "uninstall-single");
        string backupDir = Path.Combine(_tempRoot, "backups");
        string skillFile = Path.Combine(installBase, ".cursor", "skills", "demo", "SKILL.md");
        string ruleFile = Path.Combine(installBase, ".cursor", "rules", "demo.mdc");
        string manifestFile = Path.Combine(installBase, ".cursor", "agent-manifest.json");
        string userMcpFile = Path.Combine(installBase, ".cursor", "mcp.json");

        Directory.CreateDirectory(Path.GetDirectoryName(skillFile)!);
        Directory.CreateDirectory(Path.GetDirectoryName(ruleFile)!);
        await File.WriteAllTextAsync(skillFile, "# demo skill");
        await File.WriteAllTextAsync(ruleFile, "# demo rule");
        await File.WriteAllTextAsync(manifestFile, "{\"agent\":\"cursor\"}");
        await File.WriteAllTextAsync(userMcpFile, "{\"mcpServers\":{}}");

        var installer = new Installer();
        var result = await installer.UninstallForAgentAsync(TargetAgent.Cursor, installBase, backupDir);

        Assert.IsTrue(result.Success);
        Assert.AreEqual(2, result.RemovedDirectories);
        Assert.IsTrue(result.RemovedManifest);
        Assert.IsFalse(string.IsNullOrWhiteSpace(result.BackupPath));
        Assert.IsTrue(File.Exists(result.BackupPath!));

        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".cursor", "skills")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".cursor", "rules")));
        Assert.IsFalse(File.Exists(manifestFile));
        Assert.IsTrue(File.Exists(userMcpFile));

        var cursorStatus = installer.GetAgentInstallationStatus(installBase)
            .Single(s => s.Agent == TargetAgent.Cursor);
        Assert.IsFalse(cursorStatus.IsInstalled);

        using var archive = ZipFile.OpenRead(result.BackupPath!);
        var entries = archive.Entries.Select(e => e.FullName.Replace('\\', '/')).ToList();
        Assert.IsTrue(entries.Any(e => e.EndsWith("skills/demo/SKILL.md", StringComparison.OrdinalIgnoreCase)));
        Assert.IsTrue(entries.Any(e => e.EndsWith("rules/demo.mdc", StringComparison.OrdinalIgnoreCase)));
        Assert.IsTrue(entries.Any(e => e.EndsWith("agent-manifest.json", StringComparison.OrdinalIgnoreCase)));
    }

    [TestMethod]
    public async Task UninstallForAgentAsync_PreservesSharedDirectoriesUsedByAnotherInstalledAgent()
    {
        string installBase = Path.Combine(_tempRoot, "uninstall-shared");
        string backupDir = Path.Combine(_tempRoot, "backups");

        string cursorManifest = Path.Combine(installBase, ".cursor", "agent-manifest.json");
        string sharedCursorRule = Path.Combine(installBase, ".cursor", "rules", "shared.mdc");
        string codexManifest = Path.Combine(installBase, ".codex", "agent-manifest.json");
        string codexSkill = Path.Combine(installBase, ".codex", "skills", "codex-only", "SKILL.md");
        string sharedAgentsSkill = Path.Combine(installBase, ".agents", "skills", "shared-skill", "SKILL.md");
        string antigravityManifest = Path.Combine(installBase, ".gemini", "antigravity", "agent-manifest.json");

        Directory.CreateDirectory(Path.GetDirectoryName(sharedCursorRule)!);
        Directory.CreateDirectory(Path.GetDirectoryName(codexSkill)!);
        Directory.CreateDirectory(Path.GetDirectoryName(sharedAgentsSkill)!);
        Directory.CreateDirectory(Path.GetDirectoryName(antigravityManifest)!);

        await File.WriteAllTextAsync(cursorManifest, "{\"agent\":\"cursor\"}");
        await File.WriteAllTextAsync(sharedCursorRule, "# cursor rule");
        await File.WriteAllTextAsync(codexManifest, "{\"agent\":\"codex\"}");
        await File.WriteAllTextAsync(codexSkill, "# codex skill");
        await File.WriteAllTextAsync(sharedAgentsSkill, "# shared agents skill");
        await File.WriteAllTextAsync(antigravityManifest, "{\"agent\":\"antigravity\"}");

        var installer = new Installer();
        var result = await installer.UninstallForAgentAsync(TargetAgent.Codex, installBase, backupDir);

        Assert.IsTrue(result.Success);
        Assert.IsTrue(result.RemovedManifest);
        Assert.IsFalse(File.Exists(codexManifest));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".codex", "skills")));

        // Shared dirs still claimed by Cursor (.cursor/rules) and Antigravity (.agents/skills) stay intact
        Assert.IsTrue(File.Exists(sharedCursorRule));
        Assert.IsTrue(File.Exists(sharedAgentsSkill));

        var statuses = installer.GetAgentInstallationStatus(installBase);
        Assert.IsFalse(statuses.Single(s => s.Agent == TargetAgent.Codex).IsInstalled);
        Assert.IsTrue(statuses.Single(s => s.Agent == TargetAgent.Cursor).IsInstalled);
        Assert.IsTrue(statuses.Single(s => s.Agent == TargetAgent.Antigravity).IsInstalled);
    }

    [TestMethod]
    public async Task UninstallForAgentAsync_NothingInstalled_ReturnsZeroWithoutBackup()
    {
        string installBase = Path.Combine(_tempRoot, "uninstall-empty");
        string backupDir = Path.Combine(_tempRoot, "backups");
        Directory.CreateDirectory(installBase);

        var installer = new Installer();
        var result = await installer.UninstallForAgentAsync(TargetAgent.ClaudeCode, installBase, backupDir);

        Assert.IsTrue(result.Success);
        Assert.AreEqual(0, result.RemovedDirectories);
        Assert.IsFalse(result.RemovedManifest);
        Assert.IsNull(result.BackupPath);
    }

    [TestMethod]
    public async Task UninstallForAllAgentsAsync_RemovesAllAgentsIncludingSharedDirsAndManifests()
    {
        string installBase = Path.Combine(_tempRoot, "uninstall-all");
        string backupDir = Path.Combine(_tempRoot, "backups");

        string cursorManifest = Path.Combine(installBase, ".cursor", "agent-manifest.json");
        string cursorRule = Path.Combine(installBase, ".cursor", "rules", "core.mdc");
        string cursorMcp = Path.Combine(installBase, ".cursor", "mcp.json");
        string codexManifest = Path.Combine(installBase, ".codex", "agent-manifest.json");
        string codexSkill = Path.Combine(installBase, ".codex", "skills", "s1", "SKILL.md");
        string sharedSkill = Path.Combine(installBase, ".agents", "skills", "s2", "SKILL.md");
        string antigravityManifest = Path.Combine(installBase, ".gemini", "antigravity", "agent-manifest.json");
        string geminiRule = Path.Combine(installBase, ".gemini", "rules", "g1.mdc");

        foreach (string p in new[] { cursorRule, codexSkill, sharedSkill, antigravityManifest, geminiRule })
            Directory.CreateDirectory(Path.GetDirectoryName(p)!);

        await File.WriteAllTextAsync(cursorManifest, "{\"agent\":\"cursor\"}");
        await File.WriteAllTextAsync(cursorRule, "# core");
        await File.WriteAllTextAsync(cursorMcp, "{\"mcpServers\":{}}");
        await File.WriteAllTextAsync(codexManifest, "{\"agent\":\"codex\"}");
        await File.WriteAllTextAsync(codexSkill, "# codex");
        await File.WriteAllTextAsync(sharedSkill, "# shared");
        await File.WriteAllTextAsync(antigravityManifest, "{\"agent\":\"antigravity\"}");
        await File.WriteAllTextAsync(geminiRule, "# gemini");

        var installer = new Installer();
        var summary = await installer.UninstallForAllAgentsAsync(installBase, backupDir);

        Assert.IsTrue(summary.Success);
        Assert.AreEqual(3, summary.UninstalledAgents);
        Assert.AreEqual(0, summary.Failures.Count);
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".cursor", "rules")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".codex", "skills")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".agents", "skills")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".gemini", "rules")));
        Assert.IsFalse(File.Exists(cursorManifest));
        Assert.IsFalse(File.Exists(codexManifest));
        Assert.IsFalse(File.Exists(antigravityManifest));
        Assert.IsTrue(File.Exists(cursorMcp));
        Assert.IsTrue(installer.GetAgentInstallationStatus(installBase).All(s => !s.IsInstalled));
    }

    [TestMethod]
    public void Localization_ContainsUninstallAndCleanReinstallKeysInViAndEn()
    {
        string[] requiredKeys =
        {
            "agent.clean_reinstall_all",
            "agent.clean_reinstall_confirm_title",
            "agent.clean_reinstall_confirm_msg",
            "agent.uninstall_all",
            "agent.uninstall_all_confirm_title",
            "agent.uninstall_all_confirm_msg",
            "agent.uninstall_all_success",
            "agent.uninstall_all_none",
            "agent.uninstall_one",
            "agent.uninstall_one_confirm_title",
            "agent.uninstall_one_confirm_msg",
            "agent.uninstall_one_success",
            "agent.uninstall_one_none",
            "agent.uninstall_failed",
            "vibe_tool.orca",
            "vibe_tool.orca_desc",
            "vibe_tool.t3",
            "vibe_tool.t3_desc",
        };

        foreach (string lang in new[] { "vi", "en" })
        {
            LocalizationService.SetCulture(lang);
            foreach (string key in requiredKeys)
            {
                string val = LocalizationService.T(key);
                Assert.AreNotEqual(key, val, $"Missing localization key '{key}' for '{lang}'.");
                Assert.IsFalse(string.IsNullOrWhiteSpace(val), $"Empty localization key '{key}' for '{lang}'.");
            }
        }
    }

    [TestMethod]
    public async Task OrcaAndT3_AreRegisteredInCatalogWithExpectedPathsAndUninstallCleanly()
    {
        var orca = Installer.GetAgentConfig(TargetAgent.Orca);
        var t3 = Installer.GetAgentConfig(TargetAgent.T3);

        Assert.IsNotNull(orca);
        Assert.IsNotNull(t3);
        Assert.AreEqual("Orca", orca!.Name);
        Assert.AreEqual("T3 Code", t3!.Name);
        Assert.AreEqual(".orca", orca.GlobalRoot);
        Assert.AreEqual(".t3", t3.GlobalRoot);
        Assert.IsTrue(orca.SupportsMcp);
        Assert.IsTrue(t3.SupportsMcp);
        Assert.IsTrue(orca.SupportsRules);
        Assert.IsTrue(t3.SupportsRules);

        string installBase = Path.Combine(_tempRoot, "orca-t3-profile");
        string backupDir = Path.Combine(_tempRoot, "backups");

        Assert.AreEqual(Path.Combine(installBase, ".orca"), Installer.GetAgentRoot(TargetAgent.Orca, installBase));
        Assert.AreEqual(Path.Combine(installBase, ".t3"), Installer.GetAgentRoot(TargetAgent.T3, installBase));
        Assert.IsTrue(Installer.GetMcpConfigPath(TargetAgent.Orca).EndsWith(Path.Combine(".orca", "mcp.json"), StringComparison.OrdinalIgnoreCase));
        Assert.IsTrue(Installer.GetMcpConfigPath(TargetAgent.T3).EndsWith(Path.Combine(".t3", "mcp.json"), StringComparison.OrdinalIgnoreCase));
        Assert.IsTrue(Installer.GetHooksConfigPath(TargetAgent.Orca).EndsWith(Path.Combine(".orca", "hooks.json"), StringComparison.OrdinalIgnoreCase));
        Assert.IsTrue(Installer.GetHooksConfigPath(TargetAgent.T3).EndsWith(Path.Combine(".t3", "hooks.json"), StringComparison.OrdinalIgnoreCase));

        CollectionAssert.AreEquivalent(
            new[] { Path.Combine(installBase, ".orca", "skills"), Path.Combine(installBase, ".agents", "skills") },
            Installer.ResolveCategoryTargets(orca, installBase, "skills", isCategory: true));
        CollectionAssert.AreEquivalent(
            new[] { Path.Combine(installBase, ".t3", "skills"), Path.Combine(installBase, ".agents", "skills") },
            Installer.ResolveCategoryTargets(t3, installBase, "skills", isCategory: true));

        // Populate both agents and verify uninstalling Orca preserves shared .agents/skills while T3 remains installed
        string orcaSkill = Path.Combine(installBase, ".orca", "skills", "s1", "SKILL.md");
        string orcaManifest = Path.Combine(installBase, ".orca", "agent-manifest.json");
        string t3Skill = Path.Combine(installBase, ".t3", "skills", "s2", "SKILL.md");
        string t3Manifest = Path.Combine(installBase, ".t3", "agent-manifest.json");
        string sharedSkill = Path.Combine(installBase, ".agents", "skills", "shared", "SKILL.md");

        foreach (string p in new[] { orcaSkill, t3Skill, sharedSkill })
            Directory.CreateDirectory(Path.GetDirectoryName(p)!);
        await File.WriteAllTextAsync(orcaSkill, "# orca");
        await File.WriteAllTextAsync(orcaManifest, "{\"agent\":\"orca\"}");
        await File.WriteAllTextAsync(t3Skill, "# t3");
        await File.WriteAllTextAsync(t3Manifest, "{\"agent\":\"t3\"}");
        await File.WriteAllTextAsync(sharedSkill, "# shared");

        var installer = new Installer();
        var orcaUninstall = await installer.UninstallForAgentAsync(TargetAgent.Orca, installBase, backupDir);
        Assert.IsTrue(orcaUninstall.Success);
        Assert.IsTrue(orcaUninstall.RemovedManifest);
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".orca", "skills")));
        Assert.IsTrue(File.Exists(sharedSkill));
        Assert.IsTrue(File.Exists(t3Manifest));

        var t3Uninstall = await installer.UninstallForAgentAsync(TargetAgent.T3, installBase, backupDir);
        Assert.IsTrue(t3Uninstall.Success);
        Assert.IsTrue(t3Uninstall.RemovedManifest);
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".t3", "skills")));
        Assert.IsFalse(Directory.Exists(Path.Combine(installBase, ".agents", "skills")));
    }
}
