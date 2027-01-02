using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Linq;

namespace CursorSetupWpf.Models
{
    public class SetupCategory : INotifyPropertyChanged
    {
        private bool _isExpanded = true;
        private int _selectedCount;

        public string Name { get; set; } = "";
        public bool IsCore { get; set; }
        public ObservableCollection<SetupItem> Items { get; set; } = new();

        public bool IsExpanded
        {
            get => _isExpanded;
            set { _isExpanded = value; OnPropertyChanged(nameof(IsExpanded)); }
        }

        public int SelectedCount
        {
            get => _selectedCount;
            set { _selectedCount = value; OnPropertyChanged(nameof(SelectedCount)); }
        }

        public int TotalCount => Items.Count;
        public bool AllSelected => Items.All(i => i.IsSelected);

        public string SelectionLabel => $"{SelectedCount}/{TotalCount}";

        public void UpdateSelection()
        {
            SelectedCount = Items.Count(i => i.IsSelected);
            OnPropertyChanged(nameof(AllSelected));
            OnPropertyChanged(nameof(SelectionLabel));
        }

        public void SelectAll(bool selected)
        {
            foreach (var item in Items)
                item.IsSelected = selected;
            UpdateSelection();
        }

        public event PropertyChangedEventHandler? PropertyChanged;
        protected void OnPropertyChanged(string name) =>
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
    }

    public class SetupItem : INotifyPropertyChanged
    {
        private bool _isSelected = true;
        private string _description = "";
        public event PropertyChangedEventHandler? PropertyChanged;

        public int Index { get; set; }
        public string Name { get; set; } = "";

        public bool IsSelected
        {
            get => _isSelected;
            set { _isSelected = value; PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(IsSelected))); }
        }

        public string Description
        {
            get => _description;
            set { _description = value; PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(nameof(Description))); }
        }
    }

    public class SetupConfig
    {
        public string InstallPath { get; set; } = "";
        public bool ForceOverwrite { get; set; }
        public bool CleanInstall { get; set; }
        public string BackupDirectory { get; set; } = "";
        public bool SkipCursorCheck { get; set; }
        public bool BuildMemory { get; set; }
        public bool CompileKnowledge { get; set; }
        public bool BuildIndex { get; set; }
        public bool BuildEmbeddings { get; set; }
        public bool PackageFramework { get; set; }
        public bool EnablePreScanHook { get; set; } = true;
        public bool EnablePostInstallHook { get; set; } = true;
        public bool AutoConfigureProjectHooks { get; set; } = true;
        public string PreScanScript { get; set; } = "-m vibe_framework scan";
        public string PostInstallScript { get; set; } = "-m vibe_framework.indexer";
    }

    public class CategorySelection
    {
        public string Category { get; set; } = "";
        public HashSet<string> SelectedItems { get; set; } = new();
    }

    /// <summary>
    /// Status of an MCP server (framework, autopilot, memory, browser, vercel, ...).
    /// Surfaces whether the server is installed and how many tools it provides.
    /// </summary>
    public class McpServerStatus : INotifyPropertyChanged
    {
        private bool _isInstalled;
        private int _toolCount;
        private DateTime? _lastSync;
        private string _configPath = "";
        private string _status = "";
        private string _command = "";
        private string _args = "";
        private string _cwd = "";
        private string _url = "";

        public string Name { get; set; } = "";
        public string DisplayName { get; set; } = "";
        public string Description { get; set; } = "";
        public string ServerKey { get; set; } = ""; // The key used inside mcp.json

        // New fields for enhanced server configuration
        public string Command
        {
            get => _command;
            set { _command = value; OnPropertyChanged(nameof(Command)); }
        }
        
        public string Args
        {
            get => _args;
            set { _args = value; OnPropertyChanged(nameof(Args)); }
        }
        
        public string Cwd
        {
            get => _cwd;
            set { _cwd = value; OnPropertyChanged(nameof(Cwd)); }
        }
        
        public string Url
        {
            get => _url;
            set { _url = value; OnPropertyChanged(nameof(Url)); }
        }
        
        public bool IsUrlBased { get; set; } = false;

        public bool IsInstalled
        {
            get => _isInstalled;
            set
            {
                if (_isInstalled == value) return;
                _isInstalled = value;
                OnPropertyChanged(nameof(IsInstalled));
                OnPropertyChanged(nameof(StatusIcon));
                OnPropertyChanged(nameof(StatusText));
            }
        }

        public int ToolCount
        {
            get => _toolCount;
            set
            {
                if (_toolCount == value) return;
                _toolCount = value;
                OnPropertyChanged(nameof(ToolCount));
                OnPropertyChanged(nameof(StatusText));
            }
        }

        public DateTime? LastSync
        {
            get => _lastSync;
            set
            {
                if (_lastSync == value) return;
                _lastSync = value;
                OnPropertyChanged(nameof(LastSync));
                OnPropertyChanged(nameof(LastSyncText));
            }
        }

        public string ConfigPath
        {
            get => _configPath;
            set { _configPath = value; OnPropertyChanged(nameof(ConfigPath)); }
        }

        public string Status
        {
            get => _status;
            set
            {
                if (_status == value) return;
                _status = value;
                OnPropertyChanged(nameof(Status));
            }
        }

        public string StatusIcon => IsInstalled ? "\uE73E" : "\uE711"; // check / cancel
        public string StatusText
        {
            get
            {
                if (!IsInstalled) return "Not Installed";
                if (ToolCount > 0) return $"Installed ({ToolCount} tools)";
                return "Installed";
            }
        }
        public string LastSyncText =>
            LastSync.HasValue ? LastSync.Value.ToString("yyyy-MM-dd HH:mm") : "Never";

        public event PropertyChangedEventHandler? PropertyChanged;
        protected void OnPropertyChanged(string name) =>
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
    }

    /// <summary>
    /// Defines the default MCP servers for the framework.
    /// </summary>
    public static class DefaultMcpServers
    {
        public static readonly McpServerStatus[] Servers = new[]
        {
            new McpServerStatus
            {
                Name = "vibe-framework",
                DisplayName = "Vibe Framework",
                Description = "Rules, skills, agents registry with LRU caching",
                ServerKey = "vibe-framework",
                Command = "python",
                Args = "-m cursor_framework_mcp.server",
                Cwd = "${CURSOR_PROJECT}/tools/cursor-framework-mcp",
                ToolCount = 9
            },
            new McpServerStatus
            {
                Name = "cursor-autopilot",
                DisplayName = "Cursor Autopilot",
                Description = "Auto-execution engine for workflows, gates, and suggestions",
                ServerKey = "cursor-autopilot",
                Command = "python",
                Args = "-m cursor_autopilot_mcp.server",
                Cwd = "${CURSOR_PROJECT}/tools/cursor-autopilot-mcp",
                ToolCount = 8
            },
            new McpServerStatus
            {
                Name = "cursor-memory",
                DisplayName = "Cursor Memory",
                Description = "Persistent workspace memory and context management",
                ServerKey = "cursor-memory",
                Command = "python",
                Args = "-m cursor_memory_mcp.server",
                Cwd = "${CURSOR_PROJECT}/tools/cursor-memory-mcp",
                ToolCount = 9
            },
            new McpServerStatus
            {
                Name = "vercel",
                DisplayName = "Vercel",
                Description = "Vercel deployment integration and monitoring",
                ServerKey = "vercel",
                IsUrlBased = true,
                Url = "https://mcp.vercel.com",
                ToolCount = 5
            },
            new McpServerStatus
            {
                Name = "browser",
                DisplayName = "Browser MCP",
                Description = "Browser automation via CDP — navigate, snapshot, click, type, screenshot",
                ServerKey = "browser",
                Command = "npx",
                Args = "-y @playwright/mcp@0.0.86",
                ToolCount = 15
            },
            new McpServerStatus
            {
                Name = "gflow-cli",
                DisplayName = "gflow-cli",
                Description = "Google Flow image/video MCP — Nano Banana 2.1, Imagen 4, Veo 3.1",
                ServerKey = "gflow-cli",
                Command = "gflow",
                Args = "mcp run",
                Cwd = "${CURSOR_PROJECT}",
                ToolCount = 27
            },
            new McpServerStatus
            {
                Name = "pinterest",
                DisplayName = "Pinterest MCP",
                Description = "Pinterest image/video search, extraction and safe download",
                ServerKey = "pinterest",
                Command = "python",
                Args = "mcp/pinterest_server.py",
                Cwd = "${CURSOR_PROJECT}",
                ToolCount = 12
            },
            new McpServerStatus
            {
                Name = "file-ops",
                DisplayName = "File Operations MCP",
                Description = "Safe workspace file operations — search, read, copy, move and path helpers",
                ServerKey = "file-ops",
                Command = "python",
                Args = "mcp/file_server.py",
                Cwd = "${CURSOR_PROJECT}",
                ToolCount = 9
            },
            new McpServerStatus
            {
                Name = "second-brain",
                DisplayName = "Second Brain MCP",
                Description = "Token-saving grounded RAG, source freshness verification, and anti-repetition AI advisor",
                ServerKey = "second-brain",
                Command = "python",
                Args = "mcp/second_brain_server.py",
                Cwd = "${CURSOR_PROJECT}",
                ToolCount = 12
            },
            new McpServerStatus
            {
                Name = "prompting-catalog",
                DisplayName = "Prompting UI Catalog",
                Description = "Offline UI pattern catalog — 37 layouts, 161 specimens, 29 App Kits, 15 templates (EN/VI)",
                ServerKey = "prompting-catalog",
                Command = "node",
                Args = "tools/prompting-ui-mcp/mcp/catalog.mjs",
                Cwd = "${CURSOR_PROJECT}/tools/prompting-ui-mcp",
                ToolCount = 4
            },
            new McpServerStatus
            {
                Name = "prompting-studio",
                DisplayName = "Prompting UI Studio",
                Description = "3-device UI capture, viewport density metrics, flow runner, and Impeccable + mobile checks",
                ServerKey = "prompting-studio",
                Command = "node",
                Args = "tools/prompting-ui-mcp/mcp/studio.mjs",
                Cwd = "${CURSOR_PROJECT}/tools/prompting-ui-mcp",
                ToolCount = 11
            },
            new McpServerStatus
            {
                Name = "raea",
                DisplayName = "RAEA (Render Anything)",
                Description = "GPU videos, ads, motion graphics, 3D films, audio/foley & games in Solid + Three.js",
                ServerKey = "raea",
                Command = "raea",
                Args = "mcp",
                Cwd = "${CURSOR_PROJECT}",
                ToolCount = 4
            }
        };
    }

    /// <summary>
    /// A single MCP tool entry — discovered from tool catalogs.
    /// </summary>
    public class McpToolEntry
    {
        public string Name { get; set; } = "";
        public string Description { get; set; } = "";
        public string Server { get; set; } = "";
    }

    /// <summary>
    /// User preferences persisted to %APPDATA%\\cursor-setup-wpf\\settings.json.
    /// </summary>
    public class AppSettings
    {
        public string Theme { get; set; } = "Indigo"; // Indigo, Light, Dark, System
        public string Language { get; set; } = "vi"; // vi, en (Default: Vietnamese)
        public bool AutoStartWithWindows { get; set; }
        public bool NotifyOnComplete { get; set; } = true;
        public bool NotifyOnError { get; set; } = true;
        public string LogFileLocation { get; set; } = "";
        public bool AutoBackupBeforeInstall { get; set; } = true;
        public string BackupLocation { get; set; } = "";
        public string DefaultInstallPath { get; set; } = "";
    }

    /// <summary>
    /// A backup snapshot of framework configuration files.
    /// </summary>
    public class BackupSnapshot
    {
        public string Name { get; set; } = "";
        public string Path { get; set; } = "";
        public DateTime Created { get; set; }
        public long SizeBytes { get; set; }

        public string DisplayLabel =>
            $"{Name}   ·   {Created:yyyy-MM-dd HH:mm}   ·   {FormatSize(SizeBytes)}";

        static string FormatSize(long bytes)
        {
            string[] units = { "B", "KB", "MB", "GB" };
            double size = bytes;
            int unit = 0;
            while (size >= 1024 && unit < units.Length - 1)
            {
                size /= 1024;
                unit++;
            }
            return $"{size:0.#} {units[unit]}";
        }
    }

    /// <summary>
    /// Toast notification entry surfaced by ToastService.
    /// </summary>
    public class ToastNotification : INotifyPropertyChanged
    {
        private double _opacity = 1.0;
        public string Title { get; set; } = "";
        public string Message { get; set; } = "";
        public string Level { get; set; } = "info"; // success, error, info, warning
        public DateTime Created { get; set; } = DateTime.Now;
        public string Glyph => Level switch
        {
            "success" => "\uE73E",
            "error" => "\uE783",
            "warning" => "\uE7BA",
            _ => "\xE946"
        };

        public double Opacity
        {
            get => _opacity;
            set
            {
                if (Math.Abs(_opacity - value) < 0.001) return;
                _opacity = value;
                OnPropertyChanged(nameof(Opacity));
            }
        }

        public event PropertyChangedEventHandler? PropertyChanged;
        protected void OnPropertyChanged(string name) =>
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
    }
}
