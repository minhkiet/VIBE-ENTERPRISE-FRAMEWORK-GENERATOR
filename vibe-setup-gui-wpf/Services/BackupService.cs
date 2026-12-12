#nullable enable
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading.Tasks;
using CursorSetupWpf.Models;

namespace CursorSetupWpf.Services
{
    /// <summary>
    /// Backs up and restores framework configuration files (rules, skills,
    /// agents, hooks, .cursorrules, mcp.json, etc.) as zipped snapshots.
    /// </summary>
    public class BackupService
    {
        public event Action<string>? LogAppended;

        public string GetBackupDirectory(string overridePath = "")
        {
            string dir = string.IsNullOrWhiteSpace(overridePath)
                ? Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "cursor-setup-wpf", "backups")
                : overridePath;
            Directory.CreateDirectory(dir);
            return dir;
        }

        public List<BackupSnapshot> ListBackups(string directory)
        {
            var result = new List<BackupSnapshot>();
            try
            {
                if (!Directory.Exists(directory)) return result;
                foreach (var file in Directory.EnumerateFiles(directory, "*.zip", SearchOption.TopDirectoryOnly))
                {
                    var fi = new FileInfo(file);
                    result.Add(new BackupSnapshot
                    {
                        Name = Path.GetFileNameWithoutExtension(file),
                        Path = file,
                        Created = fi.CreationTime,
                        SizeBytes = fi.Length,
                    });
                }
            }
            catch { /* ignore */ }
            return result.OrderByDescending(b => b.Created).ToList();
        }

        public async Task<BackupSnapshot> CreateBackupAsync(string installPath, string directory)
        {
            return await Task.Run(() =>
            {
                string source = Installer.GetAgentRoot(TargetAgent.Cursor, installPath);
                if (!Directory.Exists(source))
                    throw new DirectoryNotFoundException(source);

                string backupLocation = Path.GetRelativePath(source, directory);
                if (!Path.IsPathRooted(backupLocation) && backupLocation != ".."
                    && !backupLocation.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal))
                    throw new IOException("Choose a backup directory outside the Cursor configuration directory.");

                Directory.CreateDirectory(directory);
                string name = $"cursor-setup-{DateTime.Now:yyyyMMdd-HHmmss}-{Guid.NewGuid():N}.zip";
                string dest = Path.Combine(directory, name);
                string partial = dest + ".tmp";
                try
                {
                    ZipFile.CreateFromDirectory(source, partial, CompressionLevel.Optimal, true);
                    File.Move(partial, dest);
                }
                finally
                {
                    File.Delete(partial);
                }

                LogAppended?.Invoke($"[BACKUP] created {dest}");

                var fi = new FileInfo(dest);
                return new BackupSnapshot
                {
                    Name = Path.GetFileNameWithoutExtension(dest),
                    Path = dest,
                    Created = fi.CreationTime,
                    SizeBytes = fi.Length,
                };
            });
        }

        public async Task<bool> RestoreBackupAsync(BackupSnapshot snapshot, string installPath)
        {
            return await Task.Run(() =>
            {
                try
                {
                    if (snapshot == null || !File.Exists(snapshot.Path))
                    {
                        LogAppended?.Invoke($"[BACKUP] restore failed: backup not found");
                        return false;
                    }
                    string target = Installer.GetAgentRoot(TargetAgent.Cursor, installPath);
                    var staging = Directory.CreateTempSubdirectory("vibe-restore-");
                    try
                    {
                        ZipFile.ExtractToDirectory(snapshot.Path, staging.FullName);
                        string source = Path.Combine(staging.FullName, ".cursor");
                        if (!Directory.Exists(source))
                        {
                            // Older snapshots made with an explicit .cursor target have no enclosing directory.
                            if (!string.Equals(target, Path.TrimEndingDirectorySeparator(Path.GetFullPath(installPath)),
                                StringComparison.OrdinalIgnoreCase))
                                throw new InvalidDataException("The archive has no .cursor folder. For an older Cursor-only backup, select the .cursor folder directly.");
                            source = staging.FullName;
                        }

                        RejectReparsePoint(target);
                        var entries = Directory.EnumerateFileSystemEntries(source, "*", SearchOption.AllDirectories)
                            .Select(path => (Source: path, Target: Path.Combine(target, Path.GetRelativePath(source, path)),
                                IsDirectory: Directory.Exists(path))).ToArray();
                        foreach (var entry in entries)
                        {
                            RejectReparsePoint(entry.Target);
                            if (entry.IsDirectory ? File.Exists(entry.Target) : Directory.Exists(entry.Target))
                                throw new IOException($"Restore conflicts with an existing path: {entry.Target}");
                        }

                        Directory.CreateDirectory(target);
                        foreach (var entry in entries.Where(entry => entry.IsDirectory))
                            Directory.CreateDirectory(entry.Target);
                        foreach (var entry in entries.Where(entry => !entry.IsDirectory))
                            File.Copy(entry.Source, entry.Target, overwrite: true);
                    }
                    finally
                    {
                        staging.Delete(recursive: true);
                    }
                    LogAppended?.Invoke($"[BACKUP] restored {snapshot.Path} → {target}");
                    return true;
                }
                catch (Exception ex)
                {
                    LogAppended?.Invoke($"[BACKUP] restore failed: {ex.Message}");
                    return false;
                }
            });
        }

        static void RejectReparsePoint(string path)
        {
            try
            {
                if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException($"Restore would write through a filesystem link: {path}");
            }
            catch (FileNotFoundException) { }
            catch (DirectoryNotFoundException) { }
        }

        public bool DeleteBackup(BackupSnapshot snapshot)
        {
            try
            {
                if (snapshot != null && File.Exists(snapshot.Path))
                {
                    File.Delete(snapshot.Path);
                    return true;
                }
            }
            catch { }
            return false;
        }
    }
}
