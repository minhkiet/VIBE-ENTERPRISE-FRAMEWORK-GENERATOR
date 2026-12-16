#nullable enable
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Threading.Tasks;

namespace CursorSetupWpf.Services
{
    public sealed record ProjectHooksStatus(
        bool Exists,
        bool HasAfterAgentResponse,
        bool HasPreCompact,
        string ConfigPath)
    {
        public bool IsConfigured => Exists && HasAfterAgentResponse && HasPreCompact;
    }

    public sealed record ProjectHooksResult(
        string ProjectPath,
        string ConfigPath,
        bool Success,
        bool Changed,
        string Message);

    public sealed record VibeCliStatus(
        bool IsInstalled,
        string? ExecutablePath,
        string? PackageDirectory,
        string Detail);

    /// <summary>
    /// Manages project-level Cursor hooks (.cursor/hooks.json) and automatic
    /// installation of the vibe-framework Python CLI required by those hooks.
    /// Kept free of WPF dependencies so it can be unit-tested directly.
    /// </summary>
    public static class ProjectHooksService
    {
        public const string CursorEventCommand = "vibe-framework cursor-event";
        public static readonly string[] RequiredHookEvents = { "afterAgentResponse", "preCompact" };

        private static readonly JsonSerializerOptions JsonOptions = new()
        {
            WriteIndented = true,
        };

        /// <summary>
        /// Normalize a workspace or .cursor path to the project root directory.
        /// </summary>
        public static string ResolveProjectRoot(string path)
        {
            if (string.IsNullOrWhiteSpace(path))
                throw new ArgumentException("Project path is required.", nameof(path));

            string full = Path.TrimEndingDirectorySeparator(Path.GetFullPath(path.Trim()));
            string leaf = Path.GetFileName(full);
            if (leaf.Equals(".cursor", StringComparison.OrdinalIgnoreCase)
                || leaf.Equals(".codex", StringComparison.OrdinalIgnoreCase)
                || leaf.Equals(".claude", StringComparison.OrdinalIgnoreCase)
                || leaf.Equals(".agents", StringComparison.OrdinalIgnoreCase))
            {
                string? parent = Path.GetDirectoryName(full);
                if (!string.IsNullOrEmpty(parent))
                    return parent;
            }
            return full;
        }

        /// <summary>
        /// Return the project-level Cursor hooks.json path (&lt;project&gt;/.cursor/hooks.json).
        /// </summary>
        public static string GetProjectHooksConfigPath(string projectPath)
        {
            string projectRoot = ResolveProjectRoot(projectPath);
            return Path.Combine(projectRoot, ".cursor", "hooks.json");
        }

        /// <summary>
        /// Returns true when the given path points to the global user profile or ~/.cursor.
        /// </summary>
        public static bool IsGlobalCursorHome(string? path)
        {
            if (string.IsNullOrWhiteSpace(path))
                return true;

            string home = Path.TrimEndingDirectorySeparator(
                Path.GetFullPath(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)));
            string projectRoot = ResolveProjectRoot(path);
            return string.Equals(projectRoot, home, StringComparison.OrdinalIgnoreCase);
        }

        /// <summary>
        /// Inspect whether a project has .cursor/hooks.json configured with
        /// afterAgentResponse and preCompact pointing to vibe-framework cursor-event.
        /// </summary>
        public static ProjectHooksStatus CheckProjectHooksStatus(string projectPath)
        {
            if (string.IsNullOrWhiteSpace(projectPath))
                return new ProjectHooksStatus(false, false, false, "");

            string configPath = GetProjectHooksConfigPath(projectPath);
            if (!File.Exists(configPath))
                return new ProjectHooksStatus(false, false, false, configPath);

            try
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(configPath));
                if (!doc.RootElement.TryGetProperty("hooks", out var hooks)
                    || hooks.ValueKind != JsonValueKind.Object)
                {
                    return new ProjectHooksStatus(true, false, false, configPath);
                }

                bool hasAfter = HasHookCommand(hooks, "afterAgentResponse", CursorEventCommand);
                bool hasPreCompact = HasHookCommand(hooks, "preCompact", CursorEventCommand);
                return new ProjectHooksStatus(true, hasAfter, hasPreCompact, configPath);
            }
            catch
            {
                return new ProjectHooksStatus(true, false, false, configPath);
            }
        }

        /// <summary>
        /// Create or idempotently merge &lt;project&gt;/.cursor/hooks.json so Cursor reports
        /// afterAgentResponse and preCompact events to vibe-framework cursor-event.
        /// Preserves all existing user hooks.
        /// </summary>
        public static ProjectHooksResult ConfigureProjectHooks(string projectPath)
        {
            if (string.IsNullOrWhiteSpace(projectPath))
                return new ProjectHooksResult("", "", false, false, "Project path is empty.");

            string projectRoot;
            string configPath;
            try
            {
                projectRoot = ResolveProjectRoot(projectPath);
                configPath = Path.Combine(projectRoot, ".cursor", "hooks.json");
            }
            catch (Exception ex)
            {
                return new ProjectHooksResult(projectPath, "", false, false, ex.Message);
            }

            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(configPath)!);

                JsonObject rootNode = new();
                bool existed = File.Exists(configPath);
                bool parsedExisting = false;

                if (existed)
                {
                    try
                    {
                        var parsed = JsonNode.Parse(File.ReadAllText(configPath));
                        if (parsed is JsonObject obj)
                        {
                            rootNode = obj;
                            parsedExisting = true;
                        }
                    }
                    catch
                    {
                        rootNode = new JsonObject();
                    }
                }

                bool changed = !existed || !parsedExisting;

                if (rootNode["version"] == null)
                {
                    rootNode["version"] = 1;
                    changed = true;
                }

                if (rootNode["hooks"] is not JsonObject hooksObj)
                {
                    hooksObj = new JsonObject();
                    rootNode["hooks"] = hooksObj;
                    changed = true;
                }

                foreach (string eventName in RequiredHookEvents)
                {
                    if (EnsureEventCommand(hooksObj, eventName, CursorEventCommand))
                        changed = true;
                }

                if (changed)
                {
                    File.WriteAllText(configPath, rootNode.ToJsonString(JsonOptions), new UTF8Encoding(false));
                }

                string msg = changed
                    ? $"Configured Cursor hooks in {configPath}"
                    : $"Cursor hooks already configured in {configPath}";
                return new ProjectHooksResult(projectRoot, configPath, true, changed, msg);
            }
            catch (Exception ex)
            {
                return new ProjectHooksResult(projectRoot, configPath, false, false, ex.Message);
            }
        }

        /// <summary>
        /// Configure Cursor hooks across multiple project directories.
        /// </summary>
        public static List<ProjectHooksResult> ConfigureProjects(IEnumerable<string> projectPaths)
        {
            var results = new List<ProjectHooksResult>();
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

            foreach (var rawPath in projectPaths)
            {
                if (string.IsNullOrWhiteSpace(rawPath)) continue;
                string normalized;
                try
                {
                    normalized = ResolveProjectRoot(rawPath);
                }
                catch (Exception ex)
                {
                    results.Add(new ProjectHooksResult(rawPath, "", false, false, ex.Message));
                    continue;
                }

                if (!seen.Add(normalized)) continue;
                results.Add(ConfigureProjectHooks(normalized));
            }

            return results;
        }

        /// <summary>
        /// Locate the vibe_framework Python package directory containing pyproject.toml.
        /// </summary>
        public static string? FindVibeFrameworkPackageDir(string? installPath = null)
        {
            var candidates = new List<string>();
            if (!string.IsNullOrWhiteSpace(installPath))
            {
                string full = Path.GetFullPath(installPath);
                candidates.Add(Path.Combine(full, "vibe_framework"));
                candidates.Add(Path.Combine(full, ".cursor", "vibe_framework"));
                string? parent = Path.GetDirectoryName(Path.TrimEndingDirectorySeparator(full));
                if (!string.IsNullOrEmpty(parent))
                    candidates.Add(Path.Combine(parent, "vibe_framework"));
            }

            AddAncestorCandidates(candidates, AppContext.BaseDirectory);
            AddAncestorCandidates(candidates, Environment.CurrentDirectory);

            string userCursor = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                ".cursor", "vibe_framework");
            candidates.Add(userCursor);

            foreach (string candidate in candidates)
            {
                try
                {
                    string normalized = Path.GetFullPath(candidate);
                    if (File.Exists(Path.Combine(normalized, "pyproject.toml")))
                        return normalized;
                }
                catch { }
            }

            return null;
        }

        /// <summary>
        /// Check whether the vibe-framework CLI executable is available for Cursor hooks.
        /// </summary>
        public static VibeCliStatus CheckVibeCliStatus(string? installPath = null)
        {
            string? pkgDir = FindVibeFrameworkPackageDir(installPath);

            // 1. Check PATH via `where vibe-framework`
            string? fromPath = FindExecutableOnPath("vibe-framework");
            if (!string.IsNullOrEmpty(fromPath))
                return new VibeCliStatus(true, fromPath, pkgDir, $"Installed on PATH: {fromPath}");

            // 2. Check standard user script directories on Windows
            string userProfile = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            var localCandidates = new List<string>
            {
                Path.Combine(userProfile, ".local", "bin", "vibe-framework.exe"),
            };

            string pythonAppData = Path.Combine(appData, "Python");
            if (Directory.Exists(pythonAppData))
            {
                try
                {
                    foreach (var pyDir in Directory.GetDirectories(pythonAppData, "Python*"))
                    {
                        localCandidates.Add(Path.Combine(pyDir, "Scripts", "vibe-framework.exe"));
                    }
                }
                catch { }
            }

            foreach (string candidate in localCandidates)
            {
                if (File.Exists(candidate))
                {
                    return new VibeCliStatus(
                        true,
                        candidate,
                        pkgDir,
                        $"Installed at {candidate} (ensure its folder is on PATH)");
                }
            }

            return new VibeCliStatus(
                false,
                null,
                pkgDir,
                pkgDir != null
                    ? "vibe-framework CLI not installed yet (package ready to install)."
                    : "vibe-framework CLI not installed and package source not found.");
        }

        /// <summary>
        /// Ensure the vibe-framework Python CLI is installed in the current user's environment
        /// so `vibe-framework cursor-event` works from Cursor hooks in any project.
        /// </summary>
        public static async Task<(bool Success, string Message)> EnsureVibeCliInstalledAsync(
            string? installPath = null,
            bool forceReinstall = false,
            Action<string>? log = null)
        {
            var status = CheckVibeCliStatus(installPath);
            if (status.IsInstalled && !forceReinstall)
            {
                log?.Invoke($"[CLI] vibe-framework already available: {status.ExecutablePath}");
                return (true, status.Detail);
            }

            string? pkgDir = status.PackageDirectory ?? FindVibeFrameworkPackageDir(installPath);
            if (string.IsNullOrEmpty(pkgDir))
            {
                string msg = "vibe_framework/pyproject.toml not found; cannot install vibe-framework CLI.";
                log?.Invoke($"[CLI] WARN: {msg}");
                return (false, msg);
            }

            string? python = FindPythonExecutable();
            if (string.IsNullOrEmpty(python))
            {
                string msg = "Python 3 executable not found; skipping automatic vibe-framework CLI install.";
                log?.Invoke($"[CLI] WARN: {msg}");
                return (false, msg);
            }

            log?.Invoke($"[CLI] Installing vibe-framework from {pkgDir} using {python}...");

            // Try standard install first (resolves dependencies if online).
            var fullArgs = new List<string> { "-m", "pip", "install", "--user" };
            if (forceReinstall)
                fullArgs.Add("--force-reinstall");
            fullArgs.Add(pkgDir);

            var (exitCode, output) = await RunProcessAsync(python, fullArgs, Path.GetDirectoryName(pkgDir) ?? pkgDir, 180, log);
            if (exitCode != 0)
            {
                log?.Invoke("[CLI] Standard pip install failed, retrying with --no-build-isolation --no-deps...");
                var fallbackArgs = new List<string> { "-m", "pip", "install", "--user", "--no-build-isolation", "--no-deps" };
                if (forceReinstall)
                    fallbackArgs.Add("--force-reinstall");
                fallbackArgs.Add(pkgDir);
                (exitCode, output) = await RunProcessAsync(python, fallbackArgs, Path.GetDirectoryName(pkgDir) ?? pkgDir, 120, log);
            }

            if (exitCode != 0)
            {
                string msg = $"pip install failed (exit {exitCode}).";
                log?.Invoke($"[CLI] WARN: {msg}");
                return (false, string.IsNullOrWhiteSpace(output) ? msg : $"{msg} {output.Trim()}");
            }

            var updated = CheckVibeCliStatus(installPath);
            if (updated.IsInstalled)
            {
                log?.Invoke($"[CLI] Installed vibe-framework CLI: {updated.ExecutablePath}");
                return (true, $"Installed vibe-framework CLI ({updated.ExecutablePath})");
            }

            log?.Invoke("[CLI] pip install succeeded, but vibe-framework.exe was not found on PATH.");
            return (true, "Installed vibe-framework Python package (add Python user Scripts folder to PATH if needed).");
        }

        private static bool HasHookCommand(JsonElement hooks, string eventName, string expectedCommand)
        {
            if (!hooks.TryGetProperty(eventName, out var arr) || arr.ValueKind != JsonValueKind.Array)
                return false;

            foreach (var entry in arr.EnumerateArray())
            {
                if (entry.ValueKind == JsonValueKind.Object
                    && entry.TryGetProperty("command", out var cmd)
                    && cmd.ValueKind == JsonValueKind.String
                    && string.Equals(cmd.GetString()?.Trim(), expectedCommand, StringComparison.OrdinalIgnoreCase))
                {
                    return true;
                }
            }
            return false;
        }

        private static bool EnsureEventCommand(JsonObject hooksObj, string eventName, string command)
        {
            JsonArray arr;
            bool changed = false;

            if (hooksObj[eventName] is JsonArray existingArr)
            {
                arr = existingArr;
            }
            else
            {
                arr = new JsonArray();
                hooksObj[eventName] = arr;
                changed = true;
            }

            foreach (var item in arr)
            {
                if (item is JsonObject obj
                    && obj["command"] is JsonValue val
                    && val.TryGetValue<string>(out var existingCmd)
                    && string.Equals(existingCmd.Trim(), command, StringComparison.OrdinalIgnoreCase))
                {
                    return changed;
                }
            }

            arr.Add(new JsonObject { ["command"] = command });
            return true;
        }

        private static void AddAncestorCandidates(List<string> candidates, string startDir)
        {
            try
            {
                string? dir = Path.GetFullPath(startDir);
                string? root = Path.GetPathRoot(dir);
                while (!string.IsNullOrEmpty(dir) && !dir.Equals(root, StringComparison.OrdinalIgnoreCase))
                {
                    candidates.Add(Path.Combine(dir, "vibe_framework"));
                    dir = Path.GetDirectoryName(dir);
                }
            }
            catch { }
        }

        private static string? FindExecutableOnPath(string commandName)
        {
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = "where",
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                };
                psi.ArgumentList.Add(commandName);
                using var p = Process.Start(psi);
                if (p == null || !p.WaitForExit(3000) || p.ExitCode != 0)
                    return null;

                string firstLine = p.StandardOutput.ReadToEnd()
                    .Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)
                    .FirstOrDefault() ?? "";
                return File.Exists(firstLine) ? firstLine : null;
            }
            catch
            {
                return null;
            }
        }

        private static string? FindPythonExecutable()
        {
            string localPrograms = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Programs", "Python");

            var candidates = new List<string> { "python", "python3" };

            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = "py",
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                };
                psi.ArgumentList.Add("-3");
                psi.ArgumentList.Add("-c");
                psi.ArgumentList.Add("import sys; print(sys.executable)");
                using var p = Process.Start(psi);
                if (p != null && p.WaitForExit(2000) && p.ExitCode == 0)
                {
                    string resolved = p.StandardOutput.ReadToEnd().Trim();
                    if (File.Exists(resolved))
                        candidates.Insert(0, resolved);
                }
            }
            catch { }

            candidates.Add(Path.Combine(localPrograms, "Python313", "python.exe"));
            candidates.Add(Path.Combine(localPrograms, "Python312", "python.exe"));
            candidates.Add(Path.Combine(localPrograms, "Python311", "python.exe"));
            candidates.Add(Path.Combine(localPrograms, "Python310", "python.exe"));
            candidates.Add(Path.Combine(localPrograms, "Python39", "python.exe"));

            foreach (string candidate in candidates)
            {
                if (string.IsNullOrWhiteSpace(candidate)) continue;
                try
                {
                    var psi = new ProcessStartInfo
                    {
                        FileName = candidate,
                        Arguments = "--version",
                        UseShellExecute = false,
                        CreateNoWindow = true,
                        RedirectStandardOutput = true,
                        RedirectStandardError = true,
                    };
                    using var p = Process.Start(psi);
                    if (p != null && p.WaitForExit(2000) && p.ExitCode == 0)
                        return candidate;
                }
                catch { }
            }

            return null;
        }

        private static async Task<(int ExitCode, string Output)> RunProcessAsync(
            string fileName,
            IEnumerable<string> arguments,
            string workingDir,
            int timeoutSec,
            Action<string>? log)
        {
            var psi = new ProcessStartInfo
            {
                FileName = fileName,
                WorkingDirectory = Directory.Exists(workingDir) ? workingDir : Environment.CurrentDirectory,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
                StandardErrorEncoding = Encoding.UTF8,
            };
            foreach (var arg in arguments)
                psi.ArgumentList.Add(arg);

            using var proc = Process.Start(psi);
            if (proc == null)
                return (-1, "Failed to start process.");

            var stdoutTask = proc.StandardOutput.ReadToEndAsync();
            var stderrTask = proc.StandardError.ReadToEndAsync();
            var exitedTask = Task.Run(() => proc.WaitForExit(timeoutSec * 1000));

            if (await Task.WhenAny(exitedTask, Task.Delay(timeoutSec * 1000)) != exitedTask)
            {
                try { proc.Kill(); } catch { }
                return (-1, "Process timed out.");
            }

            string stdout = await stdoutTask;
            string stderr = await stderrTask;
            foreach (var line in stdout.Split('\n'))
                if (!string.IsNullOrWhiteSpace(line)) log?.Invoke("    " + line.Trim());
            foreach (var line in stderr.Split('\n'))
                if (!string.IsNullOrWhiteSpace(line)) log?.Invoke("    " + line.Trim());

            return (proc.ExitCode, string.IsNullOrWhiteSpace(stderr) ? stdout : stderr);
        }
    }
}
