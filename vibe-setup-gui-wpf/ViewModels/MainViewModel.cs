#nullable enable
using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using CursorSetupWpf.Helpers;
using CursorSetupWpf.Models;
using CursorSetupWpf.Services;

namespace CursorSetupWpf.ViewModels
{
    public class MainViewModel : ViewModelBase
    {
        readonly Installer _installer = new();
        readonly SettingsService _settings = new();
        readonly BackupService _backup = new();
        readonly FrameworkRunner _framework = new();
        readonly ProjectRunner _projectRunner = new();
        readonly GitHubSkillService _githubSkills = new();
        readonly GitHubReleaseService _releases = new();
        readonly ManagedUpdateService _managedUpdates = new();
        readonly Task _categoriesLoadTask;
        readonly ToastService _toast = ToastService.Instance;

        // Navigation
        int _selectedNavIndex;
        public int SelectedNavIndex
        {
            get => _selectedNavIndex;
            set
            {
                if (value < 0) value = 0;
                if (Set(ref _selectedNavIndex, value))
                {
                    var nav = NavItems.FirstOrDefault(item => item.Index == value);
                    if (nav != null && !ReferenceEquals(_selectedNavItem, nav))
                    {
                        _selectedNavItem = nav;
                        OnPropertyChanged(nameof(SelectedNavItem));
                    }
                    OnPropertyChanged(nameof(IsInstallPage));
                    OnPropertyChanged(nameof(InstallSurfaceHint));
                    if (value == 0)
                    {
                        IsLogExpanded = true;
                    }
                }
            }
        }
        public bool IsInstallPage => SelectedNavIndex == 0;
        public string InstallSurfaceHint => IsInstallPage
            ? LocalizationService.T("install.surface_active")
            : LocalizationService.T("install.surface_inactive");

        // Collapsible Log Drawer
        bool _isLogExpanded = true;
        public bool IsLogExpanded
        {
            get => _isLogExpanded;
            set
            {
                if (Set(ref _isLogExpanded, value))
                {
                    OnPropertyChanged(nameof(LogExpandIcon));
                    OnPropertyChanged(nameof(LogToggleButtonText));
                }
            }
        }
        public string LogExpandIcon => IsLogExpanded ? "\uE70D" : "\uE70E";
        public string LogToggleButtonText => IsLogExpanded
            ? LocalizationService.T("btn.collapse")
            : LocalizationService.T("btn.expand");
        public string LogCopyLabel => LocalizationService.T("log.copy_diagnostics");
        public string LogClearLabel => LocalizationService.T("log.clear");
        public string LatestLogLine => LogLines.Count > 0 ? LogLines[^1] : "";
        public ICommand ToggleLogCommand { get; }
        public ICommand ClearLogCommand { get; }
        public ICommand CopyLogCommand { get; }
        public ICommand ClearNavSearchCommand { get; }
        public ICommand GoToPageCommand { get; }

        public ThreadSafeObservableCollection<NavItem> NavItems { get; } = new();
        public ThreadSafeObservableCollection<NavItem> FilteredNavItems { get; } = new();

        NavItem? _selectedNavItem;
        public NavItem? SelectedNavItem
        {
            get => _selectedNavItem;
            set
            {
                if (Set(ref _selectedNavItem, value) && value != null && value.Index != _selectedNavIndex)
                    SelectedNavIndex = value.Index;
            }
        }

        string _navSearchText = "";
        public string NavSearchText
        {
            get => _navSearchText;
            set
            {
                if (Set(ref _navSearchText, value))
                {
                    OnPropertyChanged(nameof(HasNavSearch));
                    ApplyNavFilter();
                }
            }
        }
        public bool HasNavSearch => !string.IsNullOrWhiteSpace(NavSearchText);
        public bool HasVisibleNavItems => FilteredNavItems.Count > 0;
        public string NavSearchPlaceholder => LocalizationService.T("nav.search_placeholder");
        public string NavNoResults => LocalizationService.T("nav.no_results");
        public string NavClearSearchLabel => LocalizationService.T("nav.clear_search");
        public string LogCountText => LogLines.Count == 0 ? "" : $"({LogLines.Count})";
        
        // ECC ViewModel - shared with ECCView for bilingual support
        public ECCViewModel ECCViewModel { get; }
        public ThreadSafeObservableCollection<SetupCategory> ComponentCategories { get; } = new();
        public ThreadSafeObservableCollection<SetupCategory> AdvancedCategories { get; } = new();
        public ThreadSafeObservableCollection<McpServerStatus> McpServers { get; } = new();
        public ThreadSafeObservableCollection<McpToolEntry> McpTools { get; } = new();
        public ThreadSafeObservableCollection<BackupSnapshot> Backups { get; } = new();
        public ThreadSafeObservableCollection<ChangelogEntry> ChangelogEntries { get; } = new();
        public ThreadSafeObservableCollection<ThemeItem> AvailableThemes { get; } = new();
        public ObservableCollection<ToastNotification> Toasts => _toast.Toasts;

        // Strings (bound directly, updated when culture changes)
        public string Str(string key) => LocalizationService.T(key);
        public string VersionChip => CurrentVersion;

        // Backing fields for localized strings (required for OnPropertyChanged to work in WPF)
        // Initialize all at once to reduce code duplication
        string _installPageTitle = "", _installPageSubtitle = "", _installButtonText = "";
        string _installPreflightTitle = "", _installPreflightHint = "";
        string _languageLabel = "", _windowTitle = "", _appBrand = "", _appBrandSubtitle = "";
        string _safetyTitle = "", _safetyBody = "", _safetyBadge = "", _operationalLogLabel = "";
        string _vibeCoderTitle = "", _mcpTitle = "", _mcpSubtitle = "", _mcpSyncAllLabel = "", _mcpCheckStatusLabel = "";
        string _mcpInstalledLabel = "", _mcpNotInstalledLabel = "", _mcpOpenConfigLabel = "", _mcpLastSyncLabel = "";
        string _hooksPageTitle = "", _hooksPageDesc = "", _hooksPrescanTitle = "", _hooksPrescanDesc = "";
        string _hooksPrescanScriptLabel = "", _hooksPostinstallTitle = "", _hooksPostinstallDesc = "";
        string _hooksPostinstallScriptLabel = "", _hooksAboutTitle = "", _hooksAboutDesc = "";
        string _hooksProjectTitle = "", _hooksProjectDesc = "", _hooksAutoInstallLabel = "";
        string _hooksCliStatusLabel = "", _hooksInstallCliLabel = "", _hooksTargetProjectLabel = "";
        string _hooksConfigureProjectLabel = "", _hooksConfigureMultiLabel = "", _hooksOpenConfigLabel = "";
        string _componentsTitle = "", _componentsSubtitle = "", _advancedTitle = "", _advancedSubtitle = "";
        string _btnSelectAll = "", _btnDeselectAll = "";
        string _installLocationLabel = "", _installLocationHint = "", _installBrowseLabel = "", _installNewFolderLabel = "";
        string _installForceLabel = "", _installCleanLabel = "", _installCleanHint = "", _installSkipCursorLabel = "", _installBuildOptionsLabel = "";
        string _installOptionalLabel = "", _installBuildOptionsDesc = "", _installBuildMemoryLabel = "";
        string _installCompileKnowledgeLabel = "", _installBuildIndexLabel = "", _installBuildEmbeddingsLabel = "";
        string _installPackageFrameworkLabel = "", _installBuildExeNote = "", _installTipLabel = "";
        string _updatesTitle = "", _updatesSubtitle = "", _updatesCheckLabel = "", _updatesDownloadLabel = "";
        string _updatesChangelogLabel = "", _updatesCurrentVersionLabel = "", _updatesLatestVersionLabel = "";
        string _backupTitle = "", _backupSubtitle = "", _backupCreateLabel = "", _backupRestoreLabel = "";
        string _backupDeleteLabel = "", _backupRefreshLabel = "", _backupLocationLabel = "", _backupBrowseLabel = "";
        string _backupAutoLabel = "", _backupEmptyLabel = "", _backupConfigurationLabel = "", _backupSnapshotsLabel = "";
        string _settingsTitle = "", _settingsSubtitle = "", _settingsThemeLabel = "";
        string _settingsAutostartLabel = "", _settingsAutostartDescLabel = "";
        string _settingsNotifyCompleteLabel = "", _settingsNotifyErrorLabel = "";
        string _settingsLogPathLabel = "", _settingsBrowseLabel = "";
        string _settingsAppearanceLabel = "", _settingsStartupLabel = "", _settingsNotificationsLabel = "";
        string _settingsLoggingLabel = "", _settingsSaveLabel = "";
        string _frameworkTitle = "", _frameworkSubtitle = "", _btnStartLabel = "", _btnOpenLabel = "";
        string _btnRunLabel = "", _btnCancelLabel = "";
        string _frameworkDashboardLabel = "", _frameworkDashboardDesc = "";
        string _frameworkGraphLabel = "", _frameworkGraphDesc = "", _frameworkApiLabel = "", _frameworkApiDesc = "";
        string _frameworkScanLabel = "", _frameworkScanDesc = "", _frameworkIndexLabel = "", _frameworkIndexDesc = "";
        string _frameworkWarmLabel = "", _frameworkWarmDesc = "", _frameworkStatsLabel = "", _frameworkStatsDesc = "";
        string _frameworkSkillGraphLabel = "", _frameworkSkillGraphDesc = "";
        string _frameworkCodeGraphLabel = "", _frameworkCodeGraphDesc = "";
        string _frameworkSessionStatsLabel = "", _frameworkSessionStatsDesc = "";
        string _frameworkClearSessionLabel = "", _frameworkClearSessionDesc = "";
        string _frameworkRunningText = "", _frameworkServersTitle = "", _frameworkBuildTitle = "";
        string _frameworkGraphTitle = "", _frameworkAboutTitle = "", _frameworkAboutDesc = "";
        string _frameworkAboutCommands = "", _frameworkAboutCommandList = "";
        string _mcpDiscoveredToolsLabel = "";
        string _projectRunnerTitle = "", _projectRunnerSubtitle = "", _projectRunnerSelectProjectLabel = "";
        string _projectRunnerBrowseLabel = "", _projectRunnerDetectedProjectsLabel = "", _projectRunnerRunOnProjectLabel = "";
        string _projectRunnerAskPlaceholder = "", _projectRunnerCurrentPathLabel = "";
        string _projectRunnerRunningLabel = "", _projectRunnerAskTitle = "", _projectRunnerAskSubtitle = "";
        string _projectRunnerRunAskLabel = "", _projectRunnerOutputLabel = "", _projectRunnerClearLabel = "";
        string _itemsUnitLabel = "", _agentTitle = "", _agentInstalledLabel = "", _agentNotInstalledLabel = "";
        string _installForAllAgentsLabel = "";
        string _agentHubTitle = "", _agentHubSubtitle = "", _agentSelectAllLabel = "", _agentDeselectAllLabel = "";
        string _agentInstallSelectedLabel = "", _agentSyncSelectedLabel = "", _agentCleanReinstallAllLabel = "", _agentUninstallAllLabel = "", _agentUninstallOneLabel = "", _agentOpenFolderLabel = "", _agentDocsLabel = "";
        string _utilitiesTitle = "", _utilitiesSubtitle = "", _skillImportTitle = "", _skillImportSubtitle = "";
        string _skillValidateLabel = "", _skillImportLabel = "", _skillWorkspaceLabel = "", _skillTargetLabel = "";
        string _skillRuntimeLabel = "", _skillBlockedLabel = "", _governanceToolsTitle = "", _openGovernanceLabel = "";
        string _skillRepoLabel = "", _skillPathLabel = "", _skillNameLabel = "", _skillBrowseLabel = "", _skillOpenLabel = "";
        string _governanceScanLabel = "", _runtimeRefreshLabel = "", _agentSelectionHint = "";

        // Properties with backing fields (will be initialized in constructor)
        public string InstallButtonText { get => _installButtonText; set => Set(ref _installButtonText, value); }
        public string LanguageLabel { get => _languageLabel; set => Set(ref _languageLabel, value); }
        public string WindowTitle { get => _windowTitle; set => Set(ref _windowTitle, value); }
        public string AppBrand { get => _appBrand; set => Set(ref _appBrand, value); }
        public string AppBrandSubtitle { get => _appBrandSubtitle; set => Set(ref _appBrandSubtitle, value); }
        public string SafetyTitle { get => _safetyTitle; set => Set(ref _safetyTitle, value); }
        public string SafetyBody { get => _safetyBody; set => Set(ref _safetyBody, value); }
        public string SafetyBadge { get => _safetyBadge; set => Set(ref _safetyBadge, value); }
        public string OperationalLogLabel { get => _operationalLogLabel; set => Set(ref _operationalLogLabel, value); }
        public string VibeCoderTitle { get => _vibeCoderTitle; set => Set(ref _vibeCoderTitle, value); }
        public string McpTitle { get => _mcpTitle; set => Set(ref _mcpTitle, value); }
        public string McpSubtitle { get => _mcpSubtitle; set => Set(ref _mcpSubtitle, value); }
        public string McpSyncAllLabel { get => _mcpSyncAllLabel; set => Set(ref _mcpSyncAllLabel, value); }
        public string McpCheckStatusLabel { get => _mcpCheckStatusLabel; set => Set(ref _mcpCheckStatusLabel, value); }
        public string McpInstalledLabel { get => _mcpInstalledLabel; set => Set(ref _mcpInstalledLabel, value); }
        public string McpNotInstalledLabel { get => _mcpNotInstalledLabel; set => Set(ref _mcpNotInstalledLabel, value); }
        public string McpOpenConfigLabel { get => _mcpOpenConfigLabel; set => Set(ref _mcpOpenConfigLabel, value); }
        public string McpLastSyncLabel { get => _mcpLastSyncLabel; set => Set(ref _mcpLastSyncLabel, value); }
        public string HooksPageTitle { get => _hooksPageTitle; set => Set(ref _hooksPageTitle, value); }
        public string HooksPageDesc { get => _hooksPageDesc; set => Set(ref _hooksPageDesc, value); }
        public string HooksPrescanTitle { get => _hooksPrescanTitle; set => Set(ref _hooksPrescanTitle, value); }
        public string HooksPrescanDesc { get => _hooksPrescanDesc; set => Set(ref _hooksPrescanDesc, value); }
        public string HooksPrescanScriptLabel { get => _hooksPrescanScriptLabel; set => Set(ref _hooksPrescanScriptLabel, value); }
        public string HooksPostinstallTitle { get => _hooksPostinstallTitle; set => Set(ref _hooksPostinstallTitle, value); }
        public string HooksPostinstallDesc { get => _hooksPostinstallDesc; set => Set(ref _hooksPostinstallDesc, value); }
        public string HooksPostinstallScriptLabel { get => _hooksPostinstallScriptLabel; set => Set(ref _hooksPostinstallScriptLabel, value); }
        public string HooksAboutTitle { get => _hooksAboutTitle; set => Set(ref _hooksAboutTitle, value); }
        public string HooksAboutDesc { get => _hooksAboutDesc; set => Set(ref _hooksAboutDesc, value); }
        public string HooksProjectTitle { get => _hooksProjectTitle; set => Set(ref _hooksProjectTitle, value); }
        public string HooksProjectDesc { get => _hooksProjectDesc; set => Set(ref _hooksProjectDesc, value); }
        public string HooksAutoInstallLabel { get => _hooksAutoInstallLabel; set => Set(ref _hooksAutoInstallLabel, value); }
        public string HooksCliStatusLabel { get => _hooksCliStatusLabel; set => Set(ref _hooksCliStatusLabel, value); }
        public string HooksInstallCliLabel { get => _hooksInstallCliLabel; set => Set(ref _hooksInstallCliLabel, value); }
        public string HooksTargetProjectLabel { get => _hooksTargetProjectLabel; set => Set(ref _hooksTargetProjectLabel, value); }
        public string HooksConfigureProjectLabel { get => _hooksConfigureProjectLabel; set => Set(ref _hooksConfigureProjectLabel, value); }
        public string HooksConfigureMultiLabel { get => _hooksConfigureMultiLabel; set => Set(ref _hooksConfigureMultiLabel, value); }
        public string HooksOpenConfigLabel { get => _hooksOpenConfigLabel; set => Set(ref _hooksOpenConfigLabel, value); }
        public string ComponentsTitle { get => _componentsTitle; set => Set(ref _componentsTitle, value); }
        public string ComponentsSubtitle { get => _componentsSubtitle; set => Set(ref _componentsSubtitle, value); }
        public string AdvancedTitle { get => _advancedTitle; set => Set(ref _advancedTitle, value); }
        public string AdvancedSubtitle { get => _advancedSubtitle; set => Set(ref _advancedSubtitle, value); }
        public string BtnSelectAll { get => _btnSelectAll; set => Set(ref _btnSelectAll, value); }
        public string BtnDeselectAll { get => _btnDeselectAll; set => Set(ref _btnDeselectAll, value); }
        public string InstallPageTitle { get => _installPageTitle; set => Set(ref _installPageTitle, value); }
        public string InstallPreflightTitle { get => _installPreflightTitle; set => Set(ref _installPreflightTitle, value); }
        public string InstallPreflightHint { get => _installPreflightHint; set => Set(ref _installPreflightHint, value); }
        public string InstallPageSubtitle { get => _installPageSubtitle; set => Set(ref _installPageSubtitle, value); }
        public string InstallLocationLabel { get => _installLocationLabel; set => Set(ref _installLocationLabel, value); }
        public string InstallLocationHint { get => _installLocationHint; set => Set(ref _installLocationHint, value); }
        public string InstallBrowseLabel { get => _installBrowseLabel; set => Set(ref _installBrowseLabel, value); }
        public string InstallNewFolderLabel { get => _installNewFolderLabel; set => Set(ref _installNewFolderLabel, value); }
        public string InstallForceLabel { get => _installForceLabel; set => Set(ref _installForceLabel, value); }
        public string InstallCleanLabel { get => _installCleanLabel; set => Set(ref _installCleanLabel, value); }
        public string InstallCleanHint { get => _installCleanHint; set => Set(ref _installCleanHint, value); }
        public string InstallSkipCursorLabel { get => _installSkipCursorLabel; set => Set(ref _installSkipCursorLabel, value); }
        public string InstallBuildOptionsLabel { get => _installBuildOptionsLabel; set => Set(ref _installBuildOptionsLabel, value); }
        public string InstallOptionalLabel { get => _installOptionalLabel; set => Set(ref _installOptionalLabel, value); }
        public string InstallBuildOptionsDesc { get => _installBuildOptionsDesc; set => Set(ref _installBuildOptionsDesc, value); }
        public string InstallBuildMemoryLabel { get => _installBuildMemoryLabel; set => Set(ref _installBuildMemoryLabel, value); }
        public string InstallCompileKnowledgeLabel { get => _installCompileKnowledgeLabel; set => Set(ref _installCompileKnowledgeLabel, value); }
        public string InstallBuildIndexLabel { get => _installBuildIndexLabel; set => Set(ref _installBuildIndexLabel, value); }
        public string InstallBuildEmbeddingsLabel { get => _installBuildEmbeddingsLabel; set => Set(ref _installBuildEmbeddingsLabel, value); }
        public string InstallPackageFrameworkLabel { get => _installPackageFrameworkLabel; set => Set(ref _installPackageFrameworkLabel, value); }
        public string InstallBuildExeNote { get => _installBuildExeNote; set => Set(ref _installBuildExeNote, value); }
        public string InstallTipLabel { get => _installTipLabel; set => Set(ref _installTipLabel, value); }
        public string UpdatesTitle { get => _updatesTitle; set => Set(ref _updatesTitle, value); }
        public string UpdatesSubtitle { get => _updatesSubtitle; set => Set(ref _updatesSubtitle, value); }
        public string UpdatesCheckLabel { get => _updatesCheckLabel; set => Set(ref _updatesCheckLabel, value); }
        public string UpdatesDownloadLabel { get => _updatesDownloadLabel; set => Set(ref _updatesDownloadLabel, value); }
        public string UpdatesChangelogLabel { get => _updatesChangelogLabel; set => Set(ref _updatesChangelogLabel, value); }
        public string UpdatesCurrentVersionLabel { get => _updatesCurrentVersionLabel; set => Set(ref _updatesCurrentVersionLabel, value); }
        public string UpdatesLatestVersionLabel { get => _updatesLatestVersionLabel; set => Set(ref _updatesLatestVersionLabel, value); }
        public string BackupTitle { get => _backupTitle; set => Set(ref _backupTitle, value); }
        public string BackupSubtitle { get => _backupSubtitle; set => Set(ref _backupSubtitle, value); }
        public string BackupCreateLabel { get => _backupCreateLabel; set => Set(ref _backupCreateLabel, value); }
        public string BackupRestoreLabel { get => _backupRestoreLabel; set => Set(ref _backupRestoreLabel, value); }
        public string BackupDeleteLabel { get => _backupDeleteLabel; set => Set(ref _backupDeleteLabel, value); }
        public string BackupRefreshLabel { get => _backupRefreshLabel; set => Set(ref _backupRefreshLabel, value); }
        public string BackupLocationLabel { get => _backupLocationLabel; set => Set(ref _backupLocationLabel, value); }
        public string BackupBrowseLabel { get => _backupBrowseLabel; set => Set(ref _backupBrowseLabel, value); }
        public string BackupAutoLabel { get => _backupAutoLabel; set => Set(ref _backupAutoLabel, value); }
        public string BackupEmptyLabel { get => _backupEmptyLabel; set => Set(ref _backupEmptyLabel, value); }
        public string BackupConfigurationLabel { get => _backupConfigurationLabel; set => Set(ref _backupConfigurationLabel, value); }
        public string BackupSnapshotsLabel { get => _backupSnapshotsLabel; set => Set(ref _backupSnapshotsLabel, value); }
        public string SettingsTitle { get => _settingsTitle; set => Set(ref _settingsTitle, value); }
        public string SettingsSubtitle { get => _settingsSubtitle; set => Set(ref _settingsSubtitle, value); }
        public string SettingsThemeLabel { get => _settingsThemeLabel; set => Set(ref _settingsThemeLabel, value); }
        public string SettingsAutostartLabel { get => _settingsAutostartLabel; set => Set(ref _settingsAutostartLabel, value); }
        public string SettingsAutostartDescLabel { get => _settingsAutostartDescLabel; set => Set(ref _settingsAutostartDescLabel, value); }
        public string SettingsNotifyCompleteLabel { get => _settingsNotifyCompleteLabel; set => Set(ref _settingsNotifyCompleteLabel, value); }
        public string SettingsNotifyErrorLabel { get => _settingsNotifyErrorLabel; set => Set(ref _settingsNotifyErrorLabel, value); }
        public string SettingsLogPathLabel { get => _settingsLogPathLabel; set => Set(ref _settingsLogPathLabel, value); }
        public string SettingsBrowseLabel { get => _settingsBrowseLabel; set => Set(ref _settingsBrowseLabel, value); }
        public string SettingsAppearanceLabel { get => _settingsAppearanceLabel; set => Set(ref _settingsAppearanceLabel, value); }
        public string SettingsStartupLabel { get => _settingsStartupLabel; set => Set(ref _settingsStartupLabel, value); }
        public string SettingsNotificationsLabel { get => _settingsNotificationsLabel; set => Set(ref _settingsNotificationsLabel, value); }
        public string SettingsLoggingLabel { get => _settingsLoggingLabel; set => Set(ref _settingsLoggingLabel, value); }
        public string SettingsSaveLabel { get => _settingsSaveLabel; set => Set(ref _settingsSaveLabel, value); }
        public string FrameworkTitle { get => _frameworkTitle; set => Set(ref _frameworkTitle, value); }
        public string FrameworkSubtitle { get => _frameworkSubtitle; set => Set(ref _frameworkSubtitle, value); }
        public string BtnStartLabel { get => _btnStartLabel; set => Set(ref _btnStartLabel, value); }
        public string BtnOpenLabel { get => _btnOpenLabel; set => Set(ref _btnOpenLabel, value); }
        public string BtnRunLabel { get => _btnRunLabel; set => Set(ref _btnRunLabel, value); }
        public string BtnCancelLabel { get => _btnCancelLabel; set => Set(ref _btnCancelLabel, value); }
        public string FrameworkDashboardLabel { get => _frameworkDashboardLabel; set => Set(ref _frameworkDashboardLabel, value); }
        public string FrameworkDashboardDesc { get => _frameworkDashboardDesc; set => Set(ref _frameworkDashboardDesc, value); }
        public string FrameworkGraphLabel { get => _frameworkGraphLabel; set => Set(ref _frameworkGraphLabel, value); }
        public string FrameworkGraphDesc { get => _frameworkGraphDesc; set => Set(ref _frameworkGraphDesc, value); }
        public string FrameworkApiLabel { get => _frameworkApiLabel; set => Set(ref _frameworkApiLabel, value); }
        public string FrameworkApiDesc { get => _frameworkApiDesc; set => Set(ref _frameworkApiDesc, value); }
        public string FrameworkScanLabel { get => _frameworkScanLabel; set => Set(ref _frameworkScanLabel, value); }
        public string FrameworkScanDesc { get => _frameworkScanDesc; set => Set(ref _frameworkScanDesc, value); }
        public string FrameworkIndexLabel { get => _frameworkIndexLabel; set => Set(ref _frameworkIndexLabel, value); }
        public string FrameworkIndexDesc { get => _frameworkIndexDesc; set => Set(ref _frameworkIndexDesc, value); }
        public string FrameworkWarmLabel { get => _frameworkWarmLabel; set => Set(ref _frameworkWarmLabel, value); }
        public string FrameworkWarmDesc { get => _frameworkWarmDesc; set => Set(ref _frameworkWarmDesc, value); }
        public string FrameworkStatsLabel { get => _frameworkStatsLabel; set => Set(ref _frameworkStatsLabel, value); }
        public string FrameworkStatsDesc { get => _frameworkStatsDesc; set => Set(ref _frameworkStatsDesc, value); }
        public string FrameworkSkillGraphLabel { get => _frameworkSkillGraphLabel; set => Set(ref _frameworkSkillGraphLabel, value); }
        public string FrameworkSkillGraphDesc { get => _frameworkSkillGraphDesc; set => Set(ref _frameworkSkillGraphDesc, value); }
        public string FrameworkCodeGraphLabel { get => _frameworkCodeGraphLabel; set => Set(ref _frameworkCodeGraphLabel, value); }
        public string FrameworkCodeGraphDesc { get => _frameworkCodeGraphDesc; set => Set(ref _frameworkCodeGraphDesc, value); }
        public string FrameworkSessionStatsLabel { get => _frameworkSessionStatsLabel; set => Set(ref _frameworkSessionStatsLabel, value); }
        public string FrameworkSessionStatsDesc { get => _frameworkSessionStatsDesc; set => Set(ref _frameworkSessionStatsDesc, value); }
        public string FrameworkClearSessionLabel { get => _frameworkClearSessionLabel; set => Set(ref _frameworkClearSessionLabel, value); }
        public string FrameworkClearSessionDesc { get => _frameworkClearSessionDesc; set => Set(ref _frameworkClearSessionDesc, value); }
        public string FrameworkRunningText { get => _frameworkRunningText; set => Set(ref _frameworkRunningText, value); }
        public string FrameworkServersTitle { get => _frameworkServersTitle; set => Set(ref _frameworkServersTitle, value); }
        public string FrameworkBuildTitle { get => _frameworkBuildTitle; set => Set(ref _frameworkBuildTitle, value); }
        public string FrameworkGraphTitle { get => _frameworkGraphTitle; set => Set(ref _frameworkGraphTitle, value); }
        public string FrameworkAboutTitle { get => _frameworkAboutTitle; set => Set(ref _frameworkAboutTitle, value); }
        public string FrameworkAboutDesc { get => _frameworkAboutDesc; set => Set(ref _frameworkAboutDesc, value); }
        public string FrameworkAboutCommands { get => _frameworkAboutCommands; set => Set(ref _frameworkAboutCommands, value); }
        public string FrameworkAboutCommandList { get => _frameworkAboutCommandList; set => Set(ref _frameworkAboutCommandList, value); }
        public string McpDiscoveredToolsLabel { get => _mcpDiscoveredToolsLabel; set => Set(ref _mcpDiscoveredToolsLabel, value); }
        public string ProjectRunnerTitle { get => _projectRunnerTitle; set => Set(ref _projectRunnerTitle, value); }
        public string ProjectRunnerSubtitle { get => _projectRunnerSubtitle; set => Set(ref _projectRunnerSubtitle, value); }
        public string ProjectRunnerSelectProjectLabel { get => _projectRunnerSelectProjectLabel; set => Set(ref _projectRunnerSelectProjectLabel, value); }
        public string ProjectRunnerBrowseLabel { get => _projectRunnerBrowseLabel; set => Set(ref _projectRunnerBrowseLabel, value); }
        public string ProjectRunnerDetectedProjectsLabel { get => _projectRunnerDetectedProjectsLabel; set => Set(ref _projectRunnerDetectedProjectsLabel, value); }
        public string ProjectRunnerRunOnProjectLabel { get => _projectRunnerRunOnProjectLabel; set => Set(ref _projectRunnerRunOnProjectLabel, value); }
        public string ProjectRunnerAskPlaceholder { get => _projectRunnerAskPlaceholder; set => Set(ref _projectRunnerAskPlaceholder, value); }
        public string ProjectRunnerCurrentPathLabel { get => _projectRunnerCurrentPathLabel; set => Set(ref _projectRunnerCurrentPathLabel, value); }
        public string ProjectRunnerRunningLabel { get => _projectRunnerRunningLabel; set => Set(ref _projectRunnerRunningLabel, value); }
        public string ProjectRunnerAskTitle { get => _projectRunnerAskTitle; set => Set(ref _projectRunnerAskTitle, value); }
        public string ProjectRunnerAskSubtitle { get => _projectRunnerAskSubtitle; set => Set(ref _projectRunnerAskSubtitle, value); }
        public string ProjectRunnerRunAskLabel { get => _projectRunnerRunAskLabel; set => Set(ref _projectRunnerRunAskLabel, value); }
        public string ProjectRunnerOutputLabel { get => _projectRunnerOutputLabel; set => Set(ref _projectRunnerOutputLabel, value); }
        public string ProjectRunnerClearLabel { get => _projectRunnerClearLabel; set => Set(ref _projectRunnerClearLabel, value); }
        public string ItemsUnitLabel { get => _itemsUnitLabel; set => Set(ref _itemsUnitLabel, value); }
        public string AgentTitle { get => _agentTitle; set => Set(ref _agentTitle, value); }
        public string AgentInstalledLabel { get => _agentInstalledLabel; set => Set(ref _agentInstalledLabel, value); }
        public string AgentNotInstalledLabel { get => _agentNotInstalledLabel; set => Set(ref _agentNotInstalledLabel, value); }
        public string InstallForAllAgentsLabel { get => _installForAllAgentsLabel; set => Set(ref _installForAllAgentsLabel, value); }
        public string AgentHubTitle { get => _agentHubTitle; set => Set(ref _agentHubTitle, value); }
        public string AgentHubSubtitle { get => _agentHubSubtitle; set => Set(ref _agentHubSubtitle, value); }
        public string AgentSelectAllLabel { get => _agentSelectAllLabel; set => Set(ref _agentSelectAllLabel, value); }
        public string AgentDeselectAllLabel { get => _agentDeselectAllLabel; set => Set(ref _agentDeselectAllLabel, value); }
        public string AgentInstallSelectedLabel { get => _agentInstallSelectedLabel; set => Set(ref _agentInstallSelectedLabel, value); }
        public string AgentSyncSelectedLabel { get => _agentSyncSelectedLabel; set => Set(ref _agentSyncSelectedLabel, value); }
        public string AgentCleanReinstallAllLabel { get => _agentCleanReinstallAllLabel; set => Set(ref _agentCleanReinstallAllLabel, value); }
        public string AgentUninstallAllLabel { get => _agentUninstallAllLabel; set => Set(ref _agentUninstallAllLabel, value); }
        public string AgentUninstallOneLabel { get => _agentUninstallOneLabel; set => Set(ref _agentUninstallOneLabel, value); }
        public string AgentOpenFolderLabel { get => _agentOpenFolderLabel; set => Set(ref _agentOpenFolderLabel, value); }
        public string AgentDocsLabel { get => _agentDocsLabel; set => Set(ref _agentDocsLabel, value); }
        public string UtilitiesTitle { get => _utilitiesTitle; set => Set(ref _utilitiesTitle, value); }
        public string UtilitiesSubtitle { get => _utilitiesSubtitle; set => Set(ref _utilitiesSubtitle, value); }
        public string SkillImportTitle { get => _skillImportTitle; set => Set(ref _skillImportTitle, value); }
        public string SkillImportSubtitle { get => _skillImportSubtitle; set => Set(ref _skillImportSubtitle, value); }
        public string SkillValidateLabel { get => _skillValidateLabel; set => Set(ref _skillValidateLabel, value); }
        public string SkillImportLabel { get => _skillImportLabel; set => Set(ref _skillImportLabel, value); }
        public string SkillWorkspaceLabel { get => _skillWorkspaceLabel; set => Set(ref _skillWorkspaceLabel, value); }
        public string SkillTargetLabel { get => _skillTargetLabel; set => Set(ref _skillTargetLabel, value); }
        public string SkillRuntimeLabel { get => _skillRuntimeLabel; set => Set(ref _skillRuntimeLabel, value); }
        public string SkillBlockedLabel { get => _skillBlockedLabel; set => Set(ref _skillBlockedLabel, value); }
        public string GovernanceToolsTitle { get => _governanceToolsTitle; set => Set(ref _governanceToolsTitle, value); }
        public string OpenGovernanceLabel { get => _openGovernanceLabel; set => Set(ref _openGovernanceLabel, value); }
        public string SkillRepoLabel { get => _skillRepoLabel; set => Set(ref _skillRepoLabel, value); }
        public string SkillPathLabel { get => _skillPathLabel; set => Set(ref _skillPathLabel, value); }
        public string SkillNameLabel { get => _skillNameLabel; set => Set(ref _skillNameLabel, value); }
        public string SkillBrowseLabel { get => _skillBrowseLabel; set => Set(ref _skillBrowseLabel, value); }
        public string SkillOpenLabel { get => _skillOpenLabel; set => Set(ref _skillOpenLabel, value); }
        public string GovernanceScanLabel { get => _governanceScanLabel; set => Set(ref _governanceScanLabel, value); }
        public string RuntimeRefreshLabel { get => _runtimeRefreshLabel; set => Set(ref _runtimeRefreshLabel, value); }
        public string AgentSelectionHint { get => _agentSelectionHint; set => Set(ref _agentSelectionHint, value); }

        bool _isProjectRunnerRunning;
        public bool IsProjectRunnerRunning { get => _isProjectRunnerRunning; set { if (Set(ref _isProjectRunnerRunning, value)) OnPropertyChanged(nameof(IsProjectRunnerRunning)); } }

        string _projectRunnerOutput = "";
        public string ProjectRunnerOutput { get => _projectRunnerOutput; set => Set(ref _projectRunnerOutput, value); }

        string _selectedProjectPath = "";
        public string SelectedProjectPath
        {
            get => _selectedProjectPath;
            set
            {
                if (Set(ref _selectedProjectPath, value))
                {
                    if (string.IsNullOrWhiteSpace(_hookProjectPath) && !string.IsNullOrWhiteSpace(value))
                        HookProjectPath = value;
                    RefreshProjectHooksStatus();
                }
            }
        }

        string _projectRunnerAskRequest = "";
        public string ProjectRunnerAskRequest { get => _projectRunnerAskRequest; set => Set(ref _projectRunnerAskRequest, value); }

        public ObservableCollection<string> DetectedProjects { get; } = new();

        bool _isFrameworkRunning;
        public bool IsFrameworkRunning { get => _isFrameworkRunning; set { if (Set(ref _isFrameworkRunning, value)) OnPropertyChanged(nameof(IsFrameworkRunning)); } }

        string _runningCommandText = "";
        public string RunningCommandText { get => _runningCommandText; set => Set(ref _runningCommandText, value); }

        // Localization
        ObservableCollection<LanguageItem> _languages = new();
        public ObservableCollection<LanguageItem> Languages => _languages;
        LanguageItem _selectedLanguage;
        public LanguageItem SelectedLanguage
        {
            get => _selectedLanguage;
            set
            {
                if (Set(ref _selectedLanguage, value) && value != null)
                {
                    LocalizationService.SetCulture(value.Code);
                    _settings.Current.Language = value.Code;
                    _settings.Save();
                    RefreshStrings();
                }
            }
        }

        // Install path — the base directory that contains the per-agent roots.
        string _installPath = "";
        public string InstallPath
        {
            get => _installPath;
            set
            {
                if (Set(ref _installPath, value))
                {
                    OnPropertyChanged(nameof(CanInstall));
                    OnPropertyChanged(nameof(ResolvedInstallPath));
                    OnPropertyChanged(nameof(InstallTargetLabel));
                }
            }
        }

        /// <summary>
        /// Where the framework actually lands for the selected agent. Each agent
        /// owns a different configuration root, so this resolves to the Cursor
        /// folder for Cursor and to ".gemini\antigravity" for Antigravity.
        /// </summary>
        public string ResolvedInstallPath
        {
            get
            {
                if (string.IsNullOrWhiteSpace(InstallPath)) return "";
                var agent = SelectedAgent?.Agent ?? CursorSetupWpf.Services.TargetAgent.Cursor;
                return Installer.GetAgentRoot(agent, InstallPath);
            }
        }

        /// <summary>
        /// Human readable destination for the selected agent.
        /// </summary>
        public string InstallTargetLabel
        {
            get
            {
                if (string.IsNullOrWhiteSpace(ResolvedInstallPath)) return "";
                string agentName = SelectedAgent?.DisplayName ?? "Cursor IDE";
                return LocalizationService.T("install.target_prefix", agentName) + " " + ResolvedInstallPath;
            }
        }

        bool _forceOverwrite;
        public bool ForceOverwrite { get => _forceOverwrite; set => Set(ref _forceOverwrite, value); }

        bool _cleanInstall;
        public bool CleanInstall { get => _cleanInstall; set => Set(ref _cleanInstall, value); }

        bool _skipCursorCheck;
        public bool SkipCursorCheck { get => _skipCursorCheck; set => Set(ref _skipCursorCheck, value); }

        bool _buildMemory;
        public bool BuildMemory { get => _buildMemory; set => Set(ref _buildMemory, value); }

        bool _compileKnowledge;
        public bool CompileKnowledge { get => _compileKnowledge; set => Set(ref _compileKnowledge, value); }

        bool _buildIndex;
        public bool BuildIndex { get => _buildIndex; set => Set(ref _buildIndex, value); }

        bool _buildEmbeddings;
        public bool BuildEmbeddings { get => _buildEmbeddings; set => Set(ref _buildEmbeddings, value); }

        bool _packageFramework;
        public bool PackageFramework { get => _packageFramework; set => Set(ref _packageFramework, value); }

        // Hooks
        bool _enablePreScanHook = true;
        public bool EnablePreScanHook { get => _enablePreScanHook; set => Set(ref _enablePreScanHook, value); }

        bool _enablePostInstallHook = true;
        public bool EnablePostInstallHook { get => _enablePostInstallHook; set => Set(ref _enablePostInstallHook, value); }

        bool _autoConfigureProjectHooks = true;
        public bool AutoConfigureProjectHooks { get => _autoConfigureProjectHooks; set => Set(ref _autoConfigureProjectHooks, value); }

        string _hookProjectPath = "";
        public string HookProjectPath
        {
            get => _hookProjectPath;
            set
            {
                if (Set(ref _hookProjectPath, value))
                    RefreshProjectHooksStatus();
            }
        }

        string _vibeCliStatusText = "";
        public string VibeCliStatusText { get => _vibeCliStatusText; set => Set(ref _vibeCliStatusText, value); }

        string _hookProjectStatusText = "";
        public string HookProjectStatusText { get => _hookProjectStatusText; set => Set(ref _hookProjectStatusText, value); }

        string _selectedProjectHooksStatusText = "";
        public string SelectedProjectHooksStatusText { get => _selectedProjectHooksStatusText; set => Set(ref _selectedProjectHooksStatusText, value); }

        bool _isHookBusy;
        public bool IsHookBusy { get => _isHookBusy; set => Set(ref _isHookBusy, value); }

        string _preScanScript = "-m vibe_framework scan";
        public string PreScanScript { get => _preScanScript; set => Set(ref _preScanScript, value); }

        string _postInstallScript = "-m vibe_framework.indexer";
        public string PostInstallScript { get => _postInstallScript; set => Set(ref _postInstallScript, value); }

        // Progress / Status
        int _progressValue;
        public int ProgressValue { get => _progressValue; set => Set(ref _progressValue, value); }

        // Step progress: each step has a fill color and a number/check
        public Brush Step1Fill { get => _step1Fill; set => Set(ref _step1Fill, value); }
        public Brush Step2Fill { get => _step2Fill; set => Set(ref _step2Fill, value); }
        public Brush Step3Fill { get => _step3Fill; set => Set(ref _step3Fill, value); }
        public Brush Step4Fill { get => _step4Fill; set => Set(ref _step4Fill, value); }
        public Brush StepLine1Fill { get => _stepLine1Fill; set => Set(ref _stepLine1Fill, value); }
        public Brush StepLine2Fill { get => _stepLine2Fill; set => Set(ref _stepLine2Fill, value); }
        public Brush StepLine3Fill { get => _stepLine3Fill; set => Set(ref _stepLine3Fill, value); }
        public string Step1Text { get => _step1Text; set => Set(ref _step1Text, value); }
        public string Step2Text { get => _step2Text; set => Set(ref _step2Text, value); }
        public string Step3Text { get => _step3Text; set => Set(ref _step3Text, value); }
        public string Step4Text { get => _step4Text; set => Set(ref _step4Text, value); }
        public string Step1Label { get => _step1Label; set => Set(ref _step1Label, value); }
        public string Step2Label { get => _step2Label; set => Set(ref _step2Label, value); }
        public string Step3Label { get => _step3Label; set => Set(ref _step3Label, value); }
        public string Step4Label { get => _step4Label; set => Set(ref _step4Label, value); }
        Brush _step1Fill = null!;
        Brush _step2Fill = null!;
        Brush _step3Fill = null!;
        Brush _step4Fill = null!;
        Brush _stepLine1Fill = null!;
        Brush _stepLine2Fill = null!;
        Brush _stepLine3Fill = null!;
        string _step1Text = "", _step2Text = "", _step3Text = "", _step4Text = "";
        string _step1Label = "", _step2Label = "", _step3Label = "", _step4Label = "";

        // StatusText
        string _statusKey = "";
        string _statusText = "";
        public string StatusText
        {
            get => !string.IsNullOrEmpty(_statusKey)
                ? LocalizationService.T(_statusKey)
                : _statusText;
            set { _statusKey = ""; Set(ref _statusText, value); }
        }
        void SetStatusKey(string key)
        {
            _statusKey = key;
            _statusText = "";
            OnPropertyChanged(nameof(StatusText));
        }

        string _summaryText = "";
        public string SummaryText { get => _summaryText; set => Set(ref _summaryText, value); }

        bool _isInstalling;
        public bool IsInstalling
        {
            get => _isInstalling;
            set
            {
                if (Set(ref _isInstalling, value))
                {
                    OnPropertyChanged(nameof(CanInstall));
                    CommandManager.InvalidateRequerySuggested();
                }
            }
        }

        bool _isComplete;
        public bool IsComplete { get => _isComplete; set => Set(ref _isComplete, value); }

        ObservableCollection<string> _logLines = new();
        public ObservableCollection<string> LogLines => _logLines;

        public bool CanInstall => !string.IsNullOrWhiteSpace(InstallPath) && !IsInstalling;

        // ============ MCP-specific computed properties ============
        public int InstalledCount => McpServers.Count(s => s.IsInstalled);
        public int TotalCount => McpServers.Count;
        public string McpConfigPathLabel =>
            LocalizationService.T("mcp.config_path", Installer.GetMcpConfigPath(SelectedAgent?.Agent ?? TargetAgent.Cursor));

        // ============ Updates-specific computed properties ============
        static readonly Version RunningVersion = typeof(MainViewModel).Assembly.GetName().Version!;
        public string CurrentVersion => "v" + RunningVersion.ToString(RunningVersion.Revision > 0 ? 4 : 3);
        string _latestVersion = "—";
        public string LatestVersion { get => _latestVersion; private set => Set(ref _latestVersion, value); }
        bool _hasUpdate;
        public bool HasUpdate { get => _hasUpdate; private set => Set(ref _hasUpdate, value); }
        GitHubRelease? _downloadableRelease;
        bool _updateBusy;
        string _updateStatusKey = "updates.last_checked_never";
        DateTime? _lastChecked;
        public DateTime? LastChecked
        {
            get => _lastChecked;
            set { if (Set(ref _lastChecked, value)) OnPropertyChanged(nameof(LastCheckedLabel)); }
        }
        public string LastCheckedLabel =>
            LastChecked.HasValue
                ? LocalizationService.T("updates.last_checked", LastChecked.Value.ToString("yyyy-MM-dd HH:mm"))
                : LocalizationService.T("updates.last_checked_never");
        public string UpdateStatusText => LocalizationService.T(_updateStatusKey);

        void SetUpdateStatus(string key) => Set(ref _updateStatusKey, key, nameof(UpdateStatusText));

        void SetUpdateBusy(bool busy)
        {
            _updateBusy = busy;
            CommandManager.InvalidateRequerySuggested();
        }

        // ============ Backup-specific properties ============
        string _backupLocation = "";
        public string BackupLocation
        {
            get => _backupLocation;
            set { if (Set(ref _backupLocation, value)) OnPropertyChanged(nameof(HasNoBackups)); }
        }
        bool _autoBackup = true;
        public bool AutoBackup { get => _autoBackup; set => Set(ref _autoBackup, value); }
        public bool HasNoBackups => Backups.Count == 0;

        // ============ Settings-specific properties ============
        ThemeItem? _selectedTheme;
        public ThemeItem? SelectedTheme { get => _selectedTheme; set => Set(ref _selectedTheme, value); }
        public bool AutoStartWithWindows
        {
            get => _settings.Current.AutoStartWithWindows;
            set { _settings.Current.AutoStartWithWindows = value; OnPropertyChanged(nameof(AutoStartWithWindows)); }
        }
        public bool NotifyOnComplete
        {
            get => _settings.Current.NotifyOnComplete;
            set { _settings.Current.NotifyOnComplete = value; OnPropertyChanged(nameof(NotifyOnComplete)); }
        }
        public bool NotifyOnError
        {
            get => _settings.Current.NotifyOnError;
            set { _settings.Current.NotifyOnError = value; OnPropertyChanged(nameof(NotifyOnError)); }
        }
        public string LogFileLocation
        {
            get => string.IsNullOrWhiteSpace(_settings.Current.LogFileLocation)
                ? _settings.DefaultLogPath
                : _settings.Current.LogFileLocation;
            set { _settings.Current.LogFileLocation = value; OnPropertyChanged(nameof(LogFileLocation)); }
        }

        // ============ Localization Helpers ============
        
        /// <summary>
        /// Initialize all localized string properties from current culture.
        /// Call this in constructor and in RefreshStrings to update all UI labels.
        /// </summary>
        void InitLocalizedStrings()
        {
            WindowTitle = LocalizationService.T("app.title");
            AppBrand = LocalizationService.T("app.title_short");
            AppBrandSubtitle = LocalizationService.T("app.subtitle", CurrentVersion);
            SafetyTitle = LocalizationService.T("safety.title");
            SafetyBody = LocalizationService.T("safety.body");
            SafetyBadge = LocalizationService.T("safety.badge");
            OperationalLogLabel = LocalizationService.T("log.title");
            InstallButtonText = LocalizationService.T("btn.install");
            LanguageLabel = LocalizationService.T("combobox.lang");
            VibeCoderTitle = LocalizationService.T("vibe_coder.label");
            
            // MCP labels
            McpTitle = LocalizationService.T("mcp.title");
            McpSubtitle = LocalizationService.T("mcp.subtitle");
            McpSyncAllLabel = LocalizationService.T("mcp.sync_all");
            McpCheckStatusLabel = LocalizationService.T("mcp.check_status");
            McpInstalledLabel = LocalizationService.T("mcp.installed");
            McpNotInstalledLabel = LocalizationService.T("mcp.not_installed");
            McpOpenConfigLabel = LocalizationService.T("mcp.opening_config");
            McpLastSyncLabel = LocalizationService.T("mcp.last_sync",
                McpServers.FirstOrDefault()?.LastSyncText ?? LocalizationService.T("mcp.last_sync_never"));
            McpDiscoveredToolsLabel = LocalizationService.T("mcp.discovered_tools");
            
            // Hooks page
            HooksPageTitle = LocalizationService.T("hooks.page_title");
            HooksPageDesc = LocalizationService.T("hooks.page_desc");
            HooksPrescanTitle = LocalizationService.T("hooks.prescan_title");
            HooksPrescanDesc = LocalizationService.T("hooks.prescan_desc");
            HooksPrescanScriptLabel = LocalizationService.T("hooks.prescan_script_label");
            HooksPostinstallTitle = LocalizationService.T("hooks.postinstall_title");
            HooksPostinstallDesc = LocalizationService.T("hooks.postinstall_desc");
            HooksPostinstallScriptLabel = LocalizationService.T("hooks.postinstall_script_label");
            HooksAboutTitle = LocalizationService.T("hooks.about_title");
            HooksAboutDesc = LocalizationService.T("hooks.about_desc");
            HooksProjectTitle = LocalizationService.T("hooks.project_title");
            HooksProjectDesc = LocalizationService.T("hooks.project_desc");
            HooksAutoInstallLabel = LocalizationService.T("hooks.auto_install_label");
            HooksCliStatusLabel = LocalizationService.T("hooks.cli_status_label");
            HooksInstallCliLabel = LocalizationService.T("hooks.install_cli_label");
            HooksTargetProjectLabel = LocalizationService.T("hooks.target_project_label");
            HooksConfigureProjectLabel = LocalizationService.T("hooks.configure_project_label");
            HooksConfigureMultiLabel = LocalizationService.T("hooks.configure_multi_label");
            HooksOpenConfigLabel = LocalizationService.T("hooks.open_config_label");
            RefreshProjectHooksStatus();
            
            // Components
            ComponentsTitle = LocalizationService.T("components.title");
            ComponentsSubtitle = LocalizationService.T("components.subtitle");
            
            // Advanced
            AdvancedTitle = LocalizationService.T("advanced.title");
            AdvancedSubtitle = LocalizationService.T("advanced.subtitle");
            
            // Common buttons
            BtnSelectAll = LocalizationService.T("btn.select_all");
            BtnDeselectAll = LocalizationService.T("btn.deselect_all");
            
            // Install page
            InstallPageTitle = LocalizationService.T("install.page_title");
            InstallPageSubtitle = LocalizationService.T("install.page_subtitle");
            InstallPreflightTitle = LocalizationService.T("install.preflight_title");
            InstallPreflightHint = LocalizationService.T("install.preflight_hint");
            InstallLocationLabel = LocalizationService.T("install.location");
            InstallLocationHint = LocalizationService.T("install.location_hint");
            InstallBrowseLabel = LocalizationService.T("install.browse");
            InstallNewFolderLabel = LocalizationService.T("install.new_folder");
            InstallForceLabel = LocalizationService.T("install.force");
            InstallCleanLabel = LocalizationService.T("install.clean");
            InstallCleanHint = LocalizationService.T("install.clean_hint");
            InstallSkipCursorLabel = LocalizationService.T("install.skip_cursor");
            InstallBuildOptionsLabel = LocalizationService.T("install.build_options");
            InstallOptionalLabel = LocalizationService.T("install.optional");
            InstallBuildOptionsDesc = LocalizationService.T("install.build_options_desc");
            InstallBuildMemoryLabel = LocalizationService.T("install.build_memory");
            InstallCompileKnowledgeLabel = LocalizationService.T("install.compile_knowledge");
            InstallBuildIndexLabel = LocalizationService.T("install.build_index");
            InstallBuildEmbeddingsLabel = LocalizationService.T("install.build_embeddings");
            InstallPackageFrameworkLabel = LocalizationService.T("install.package_framework");
            InstallBuildExeNote = LocalizationService.T("install.build_exe_note");
            InstallTipLabel = LocalizationService.T("install.tip");
            
            // Updates
            UpdatesTitle = LocalizationService.T("updates.title");
            UpdatesSubtitle = LocalizationService.T("updates.subtitle");
            UpdatesCheckLabel = LocalizationService.T("updates.check");
            UpdatesDownloadLabel = LocalizationService.T("updates.download");
            UpdatesChangelogLabel = LocalizationService.T("updates.changelog");
            UpdatesCurrentVersionLabel = LocalizationService.T("updates.current_version");
            UpdatesLatestVersionLabel = LocalizationService.T("updates.latest_version");
            
            // Backup
            BackupTitle = LocalizationService.T("backup.title");
            BackupSubtitle = LocalizationService.T("backup.subtitle");
            BackupCreateLabel = LocalizationService.T("backup.create");
            BackupRestoreLabel = LocalizationService.T("backup.restore");
            BackupDeleteLabel = LocalizationService.T("backup.delete");
            BackupRefreshLabel = LocalizationService.T("backup.refresh");
            BackupLocationLabel = LocalizationService.T("backup.location");
            BackupBrowseLabel = LocalizationService.T("backup.browse");
            BackupAutoLabel = LocalizationService.T("backup.auto");
            BackupEmptyLabel = LocalizationService.T("backup.empty");
            BackupConfigurationLabel = LocalizationService.T("backup.configuration_label");
            BackupSnapshotsLabel = LocalizationService.T("backup.snapshots_label");
            
            // Settings
            SettingsTitle = LocalizationService.T("settings.title");
            SettingsSubtitle = LocalizationService.T("settings.subtitle");
            SettingsThemeLabel = LocalizationService.T("settings.theme");
            SettingsAutostartLabel = LocalizationService.T("settings.autostart");
            SettingsAutostartDescLabel = LocalizationService.T("settings.autostart_desc");
            SettingsNotifyCompleteLabel = LocalizationService.T("settings.notify_complete");
            SettingsNotifyErrorLabel = LocalizationService.T("settings.notify_error");
            SettingsLogPathLabel = LocalizationService.T("settings.log_path");
            SettingsBrowseLabel = LocalizationService.T("settings.browse");
            SettingsAppearanceLabel = LocalizationService.T("settings.appearance_label");
            SettingsStartupLabel = LocalizationService.T("settings.startup_label");
            SettingsNotificationsLabel = LocalizationService.T("settings.notifications_label");
            SettingsLoggingLabel = LocalizationService.T("settings.logging_label");
            SettingsSaveLabel = LocalizationService.T("settings.save_label");
            
            // Framework
            FrameworkTitle = LocalizationService.T("framework.title");
            FrameworkSubtitle = LocalizationService.T("framework.subtitle");
            BtnStartLabel = LocalizationService.T("btn.start");
            BtnOpenLabel = LocalizationService.T("btn.open");
            BtnRunLabel = LocalizationService.T("btn.run");
            BtnCancelLabel = LocalizationService.T("btn.cancel");
            FrameworkDashboardLabel = LocalizationService.T("framework.dashboard");
            FrameworkDashboardDesc = LocalizationService.T("framework.dashboard_desc");
            FrameworkGraphLabel = LocalizationService.T("framework.graph_viz");
            FrameworkGraphDesc = LocalizationService.T("framework.graph_viz_desc");
            FrameworkApiLabel = LocalizationService.T("framework.api_server");
            FrameworkApiDesc = LocalizationService.T("framework.api_server_desc");
            FrameworkScanLabel = LocalizationService.T("framework.scan");
            FrameworkScanDesc = LocalizationService.T("framework.scan_desc");
            FrameworkIndexLabel = LocalizationService.T("framework.build_index");
            FrameworkIndexDesc = LocalizationService.T("framework.build_index_desc");
            FrameworkWarmLabel = LocalizationService.T("framework.warm_cache");
            FrameworkWarmDesc = LocalizationService.T("framework.warm_cache_desc");
            FrameworkStatsLabel = LocalizationService.T("framework.stats");
            FrameworkStatsDesc = LocalizationService.T("framework.stats_desc");
            FrameworkSkillGraphLabel = LocalizationService.T("framework.skill_graph");
            FrameworkSkillGraphDesc = LocalizationService.T("framework.skill_graph_desc");
            FrameworkCodeGraphLabel = LocalizationService.T("framework.code_graph");
            FrameworkCodeGraphDesc = LocalizationService.T("framework.code_graph_desc");
            FrameworkSessionStatsLabel = LocalizationService.T("framework.session_stats");
            FrameworkSessionStatsDesc = LocalizationService.T("framework.session_stats_desc");
            FrameworkClearSessionLabel = LocalizationService.T("framework.clear_session");
            FrameworkClearSessionDesc = LocalizationService.T("framework.clear_session_desc");
            FrameworkRunningText = LocalizationService.T("framework.running");
            FrameworkServersTitle = LocalizationService.T("framework.dashboard_title");
            FrameworkBuildTitle = LocalizationService.T("framework.build_title");
            FrameworkGraphTitle = LocalizationService.T("framework.graph_title");
            FrameworkAboutTitle = LocalizationService.T("framework.about_title");
            FrameworkAboutDesc = LocalizationService.T("framework.about_desc");
            FrameworkAboutCommands = LocalizationService.T("framework.about_commands");
            FrameworkAboutCommandList = LocalizationService.T("framework.about_command_list");
            
            // Project Runner
            ProjectRunnerTitle = LocalizationService.T("project_runner.title");
            ProjectRunnerSubtitle = LocalizationService.T("project_runner.subtitle");
            ProjectRunnerSelectProjectLabel = LocalizationService.T("project_runner.select_project");
            ProjectRunnerBrowseLabel = LocalizationService.T("project_runner.browse");
            ProjectRunnerDetectedProjectsLabel = LocalizationService.T("project_runner.detected_projects");
            ProjectRunnerRunOnProjectLabel = LocalizationService.T("project_runner.run_on_project");
            ProjectRunnerAskPlaceholder = LocalizationService.T("project_runner.ask_placeholder");
            ProjectRunnerCurrentPathLabel = LocalizationService.T("project_runner.current_path");
            ProjectRunnerRunningLabel = LocalizationService.T("project_runner.running");
            ProjectRunnerAskTitle = LocalizationService.T("project_runner.ask_title");
            ProjectRunnerAskSubtitle = LocalizationService.T("project_runner.ask_subtitle");
            ProjectRunnerRunAskLabel = LocalizationService.T("project_runner.run_ask");
            ProjectRunnerOutputLabel = LocalizationService.T("project_runner.output");
            ProjectRunnerClearLabel = LocalizationService.T("project_runner.clear");
            
            // Common
            ItemsUnitLabel = LocalizationService.T("common.items_unit");
            AgentTitle = LocalizationService.T("agent.title");
            AgentInstalledLabel = LocalizationService.T("agent.installed");
            AgentNotInstalledLabel = LocalizationService.T("agent.not_installed");
            InstallForAllAgentsLabel = LocalizationService.T("install.all_agents");
            AgentHubTitle = LocalizationService.T("agent.hub_title");
            AgentHubSubtitle = LocalizationService.T("agent.hub_subtitle");
            AgentSelectAllLabel = LocalizationService.T("agent.select_all");
            AgentDeselectAllLabel = LocalizationService.T("agent.deselect_all");
            AgentInstallSelectedLabel = LocalizationService.T("agent.install_selected");
            AgentSyncSelectedLabel = LocalizationService.T("agent.sync_selected");
            AgentCleanReinstallAllLabel = LocalizationService.T("agent.clean_reinstall_all");
            AgentUninstallAllLabel = LocalizationService.T("agent.uninstall_all");
            AgentUninstallOneLabel = LocalizationService.T("agent.uninstall_one");
            AgentOpenFolderLabel = LocalizationService.T("agent.open_folder");
            AgentDocsLabel = LocalizationService.T("agent.docs");

            UtilitiesTitle = LocalizationService.T("utilities.title");
            UtilitiesSubtitle = LocalizationService.T("utilities.subtitle");
            SkillImportTitle = LocalizationService.T("skill_import.title");
            SkillImportSubtitle = LocalizationService.T("skill_import.subtitle");
            SkillValidateLabel = LocalizationService.T("skill_import.validate");
            SkillImportLabel = LocalizationService.T("skill_import.import");
            SkillWorkspaceLabel = LocalizationService.T("skill_import.workspace");
            SkillTargetLabel = LocalizationService.T("skill_import.target");
            SkillRuntimeLabel = LocalizationService.T("skill_import.runtime");
            SkillBlockedLabel = LocalizationService.T("skill_import.blocked");
            GovernanceToolsTitle = LocalizationService.T("governance.tools_title");
            OpenGovernanceLabel = LocalizationService.T("governance.open_records");
            SkillRepoLabel = LocalizationService.T("skill_import.repository");
            SkillPathLabel = LocalizationService.T("skill_import.path");
            SkillNameLabel = LocalizationService.T("skill_import.name");
            SkillBrowseLabel = LocalizationService.T("skill_import.browse");
            SkillOpenLabel = LocalizationService.T("skill_import.open");
            GovernanceScanLabel = LocalizationService.T("governance.scan");
            RuntimeRefreshLabel = LocalizationService.T("skill_import.refresh_runtime");
            AgentSelectionHint = LocalizationService.T("agent.selection_hint");
        }
        public ObservableCollection<AgentSelectionItem> AvailableAgents { get; } = new();
        AgentSelectionItem? _selectedAgent;
        public AgentSelectionItem? SelectedAgent
        {
            get => _selectedAgent;
            set
            {
                if (Set(ref _selectedAgent, value) && value != null)
                {
                    OnPropertyChanged(nameof(SelectedAgentName));
                    OnPropertyChanged(nameof(SelectedAgentPrefix));
                    OnPropertyChanged(nameof(SelectedAgentPath));
                    OnPropertyChanged(nameof(IsClaudeCodeSelected));
                    OnPropertyChanged(nameof(IsGrokSelected));
                    OnPropertyChanged(nameof(IsCodexSelected));
                    OnPropertyChanged(nameof(IsCursorSelected));
                    OnPropertyChanged(nameof(IsAntigravitySelected));
                    OnPropertyChanged(nameof(IsOrcaSelected));
                    OnPropertyChanged(nameof(IsT3Selected));
                    OnPropertyChanged(nameof(IsWindsurfSelected));
                    OnPropertyChanged(nameof(IsClineSelected));
                    OnPropertyChanged(nameof(IsRooSelected));
                    OnPropertyChanged(nameof(McpConfigPathLabel));
                    OnPropertyChanged(nameof(ResolvedInstallPath));
                    OnPropertyChanged(nameof(InstallTargetLabel));
                    CheckMcpStatus();
                }
            }
        }
        public string SelectedAgentName => SelectedAgent?.DisplayName ?? "Cursor IDE";
        public string SelectedAgentPrefix => SelectedAgent?.GatePrefix ?? "K";
        public string SelectedAgentPath => SelectedAgent?.SkillsPath ?? ".cursor/skills";
        public bool IsCursorSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Cursor;
        public bool IsCodexSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Codex;
        public bool IsClaudeCodeSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.ClaudeCode;
        public bool IsGrokSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Grok;
        public bool IsAntigravitySelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Antigravity;
        public bool IsOrcaSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Orca;
        public bool IsT3Selected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.T3;
        public bool IsWindsurfSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Windsurf;
        public bool IsClineSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Cline;
        public bool IsRooSelected => SelectedAgent?.Agent == CursorSetupWpf.Services.TargetAgent.Roo;

        bool _installForAllAgents;
        public bool InstallForAllAgents
        {
            get => _installForAllAgents;
            set {
                if (Set(ref _installForAllAgents, value)) {
                    // Update the label when boolean changes
                    InstallForAllAgentsLabel = value 
                        ? LocalizationService.T("install.all_agents")
                        : LocalizationService.T("install.single_agent");
                }
            }
        }

        public ObservableCollection<AgentStatusItem> AgentStatuses { get; } = new();
        public int SelectedAgentCount => AvailableAgents.Count(a => a.IsSelected);
        public int InstalledAgentCount => AvailableAgents.Count(a => a.IsInstalled);
        public string AgentFleetSummary => $"{InstalledAgentCount}/{AvailableAgents.Count} installed · {SelectedAgentCount} selected";

        // Additive GitHub skill importer state. Import is enabled only after a
        // successful dry-run for the exact same inputs.
        string _githubWorkspaceRoot = "";
        public string GithubWorkspaceRoot { get => _githubWorkspaceRoot; set { if (Set(ref _githubWorkspaceRoot, value)) { OnPropertyChanged(nameof(GithubTargetPath)); InvalidateGithubDryRun(); } } }
        public string GithubTargetPath => _githubSkills.GetTargetPath(GithubWorkspaceRoot);
        string _githubRepository = "";
        public string GithubRepository { get => _githubRepository; set { if (Set(ref _githubRepository, value)) InvalidateGithubDryRun(); } }
        string _githubSkillPath = "";
        public string GithubSkillPath { get => _githubSkillPath; set { if (Set(ref _githubSkillPath, value)) InvalidateGithubDryRun(); } }
        string _githubReference = "main";
        public string GithubReference { get => _githubReference; set { if (Set(ref _githubReference, value)) InvalidateGithubDryRun(); } }
        string _githubSkillName = "";
        public string GithubSkillName { get => _githubSkillName; set { if (Set(ref _githubSkillName, value)) InvalidateGithubDryRun(); } }
        string _githubRuntimeStatus = "BLOCKED";
        public string GithubRuntimeStatus { get => _githubRuntimeStatus; set => Set(ref _githubRuntimeStatus, value); }
        string _githubImportStatus = "BLOCKED";
        public string GithubImportStatus { get => _githubImportStatus; set => Set(ref _githubImportStatus, value); }
        string _githubImportSummary = "";
        public string GithubImportSummary { get => _githubImportSummary; set => Set(ref _githubImportSummary, value); }
        string _githubImportOutput = "";
        public string GithubImportOutput { get => _githubImportOutput; set => Set(ref _githubImportOutput, value); }
        bool _isGithubBusy;
        public bool IsGithubBusy { get => _isGithubBusy; set { if (Set(ref _isGithubBusy, value)) OnPropertyChanged(nameof(CanImportGithubSkill)); } }
        string _lastGithubDryRunKey = "";
        public bool CanImportGithubSkill => !IsGithubBusy && GithubImportStatus == "DRY_RUN_PASS" && _lastGithubDryRunKey == GithubInputKey();

        // Cross-agent commands
        public ICommand RefreshAgentStatusCommand { get; }
        public ICommand InstallForSelectedAgentCommand { get; }
        public ICommand InstallForAllAgentsCommand { get; }
        public ICommand OpenAgentDocsCommand { get; }
        public ICommand SelectAllAgentsCommand { get; }
        public ICommand DeselectAllAgentsCommand { get; }
        public ICommand InstallSelectedAgentsCommand { get; }
        public ICommand CleanReinstallAllAgentsCommand { get; }
        public ICommand UninstallAllAgentsCommand { get; }
        public ICommand UninstallAgentCommand { get; }
        public ICommand SyncSelectedMcpCommand { get; }
        public ICommand OpenAgentFolderCommand { get; }

        // ============ Commands ============
        public ICommand BrowseCommand { get; }
        public ICommand NewFolderCommand { get; }
        public ICommand InstallCommand { get; }
        public bool SuppressDialogs { get; set; }
        public ICommand CancelCommand { get; }
        public ICommand SelectAllComponentsCommand { get; }
        public ICommand DeselectAllComponentsCommand { get; }
        public ICommand SelectAllAdvancedCommand { get; }
        public ICommand DeselectAllAdvancedCommand { get; }
        public ICommand SyncMcpCommand { get; }
        public ICommand CheckMcpStatusCommand { get; }
        public ICommand OpenMcpConfigCommand { get; }
        public ICommand CheckForUpdatesCommand { get; }
        public ICommand DownloadUpdateCommand { get; }
        public ICommand CreateBackupCommand { get; }
        public ICommand RefreshBackupsCommand { get; }
        public ICommand RestoreBackupCommand { get; }
        public ICommand DeleteBackupCommand { get; }
        public ICommand BrowseBackupLocationCommand { get; }
        public ICommand SaveSettingsCommand { get; }
        public ICommand BrowseLogLocationCommand { get; }
        public ICommand DismissToastCommand { get; }
        public ICommand ValidateGithubSkillCommand { get; }
        public ICommand ImportGithubSkillCommand { get; }
        public ICommand RefreshPythonRuntimeCommand { get; }
        public ICommand OpenWorkspaceRootCommand { get; }
        public ICommand BrowseWorkspaceRootCommand { get; }
        public ICommand OpenGovernanceCommand { get; }
        public ICommand RunGovernanceScanCommand { get; }
        public ICommand OpenInstallPageCommand { get; }
        public ICommand OpenAgentsPageCommand { get; }
        public ICommand OpenUtilitiesPageCommand { get; }
        public ICommand RunGuidePreflightCommand { get; }

        string _guidePreflightStatus = "";
        public string GuidePreflightStatus { get => _guidePreflightStatus; set => Set(ref _guidePreflightStatus, value); }
        public string GuidePreflightActionLabel => LocalizationService.T("guide.action_preflight");

        // Framework commands
        public ICommand StartDashboardCommand { get; }
        public ICommand StartGraphServerCommand { get; }
        public ICommand StartApiServerCommand { get; }
        public ICommand RunFrameworkScanCommand { get; }
        public ICommand RunFrameworkIndexCommand { get; }
        public ICommand RunFrameworkWarmCommand { get; }
        public ICommand RunFrameworkStatsCommand { get; }
        public ICommand RunFrameworkGraphCommand { get; }
        public ICommand RunFrameworkDumpGraphCommand { get; }
        public ICommand RunFrameworkSessionStatsCommand { get; }
        public ICommand RunFrameworkClearSessionCommand { get; }
        public ICommand OpenBrowserCommand { get; }
        public ICommand CancelFrameworkCommand { get; }

        // Project Runner commands
        public ICommand BrowseProjectPathCommand { get; }
        public ICommand RunProjectScanCommand { get; }
        public ICommand RunProjectIndexCommand { get; }
        public ICommand RunProjectWarmCommand { get; }
        public ICommand RunProjectStatsCommand { get; }
        public ICommand RunProjectGraphCommand { get; }
        public ICommand RunProjectAskCommand { get; }
        public ICommand CancelProjectRunnerCommand { get; }
        public ICommand ClearProjectOutputCommand { get; }
        public ICommand RefreshDetectedProjectsCommand { get; }

        // Project Cursor Hooks & CLI commands
        public ICommand InstallVibeCliCommand { get; }
        public ICommand BrowseHookProjectCommand { get; }
        public ICommand ConfigureProjectHooksCommand { get; }
        public ICommand BatchConfigureProjectHooksCommand { get; }
        public ICommand OpenProjectHooksConfigCommand { get; }
        public ICommand ConfigureSelectedProjectHooksCommand { get; }

        public MainViewModel()
        {
            // Subscribe to culture changes for automatic UI refresh
            LocalizationService.CultureChanged += RefreshStrings;
            LogLines.CollectionChanged += (_, _) =>
            {
                OnPropertyChanged(nameof(LogCountText));
                OnPropertyChanged(nameof(LatestLogLine));
            };
            
            // Nav items (0 to 14)
            NavItems.Add(new NavItem { Icon = "\uE8B7", TitleKey = "tab.install", Index = 0, IsSectionStart = true, Shortcut = "Ctrl+1" });
            NavItems.Add(new NavItem { Icon = "\uE748", TitleKey = "tab.agents", Index = 1, Shortcut = "Ctrl+2" });
            NavItems.Add(new NavItem { Icon = "\uE943", TitleKey = "tab.components", Index = 2, IsSectionStart = true, Shortcut = "Ctrl+3" });
            NavItems.Add(new NavItem { Icon = "\uE713", TitleKey = "tab.advanced", Index = 3, Shortcut = "Ctrl+4" });
            NavItems.Add(new NavItem { Icon = "\uE768", TitleKey = "tab.hooks", Index = 4, Shortcut = "Ctrl+5" });
            NavItems.Add(new NavItem { Icon = "\uE74C", TitleKey = "tab.utilities", Index = 5, IsSectionStart = true, Shortcut = "Ctrl+6" });
            NavItems.Add(new NavItem { Icon = "\uE945", TitleKey = "tab.mcp", Index = 6, Shortcut = "Ctrl+7" });
            NavItems.Add(new NavItem { Icon = "\uE756", TitleKey = "tab.framework", Index = 7, IsSectionStart = true, Shortcut = "Ctrl+8" });
            NavItems.Add(new NavItem { Icon = "\uE768", TitleKey = "tab.project_runner", Index = 8, Shortcut = "Ctrl+9" });
            NavItems.Add(new NavItem { Icon = "\uE8A5", TitleKey = "tab.script_generator", Index = 9, Shortcut = "Ctrl+0" });
            NavItems.Add(new NavItem { Icon = "\uE897", TitleKey = "tab.ecc", Index = 10, IsSectionStart = true });
            NavItems.Add(new NavItem { Icon = "\uE895", TitleKey = "tab.backup", Index = 11 });
            NavItems.Add(new NavItem { Icon = "\uE777", TitleKey = "tab.updates", Index = 12 });
            NavItems.Add(new NavItem { Icon = "\uE713", TitleKey = "tab.settings", Index = 13, IsSectionStart = true });
            NavItems.Add(new NavItem { Icon = "\uE82D", TitleKey = "tab.guide", Index = 14 });
            
            _settings.Load();
            // The base folder that holds the per-agent configuration roots.
            InstallPath = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            ECCViewModel = new ECCViewModel(() => InstallPath);
            BackupLocation = _settings.DefaultBackupPath;
            GithubWorkspaceRoot = _githubSkills.FindWorkspaceRoot();
            
            // Languages (Default: Tiếng Việt)
            _languages.Add(new LanguageItem { Code = "vi", DisplayName = "Tiếng Việt" });
            _languages.Add(new LanguageItem { Code = "en", DisplayName = "English" });
            string preferredLang = string.IsNullOrWhiteSpace(_settings.Current.Language) ? "vi" : _settings.Current.Language;
            
            // Initialize all localized strings BEFORE setting culture (prevents empty UI)
            InitLocalizedStrings();
            
            // Set language AFTER initial strings are loaded
            _selectedLanguage = _languages.FirstOrDefault(l => l.Code.Equals(preferredLang, StringComparison.OrdinalIgnoreCase)) ?? _languages.First();
            LocalizationService.SetCulture(_selectedLanguage.Code);
            ApplyNavFilter();
            SelectedNavItem = NavItems[0];
            
            // Initialize Commands
            BrowseCommand = new RelayCommand(Browse);
            NewFolderCommand = new RelayCommand(NewFolder);
            InstallCommand = new AsyncRelayCommand(InstallAsync);
            CancelCommand = new RelayCommand(Cancel);

            // Component/Advanced selection commands
            SelectAllComponentsCommand = new RelayCommand(_ => SelectAll(ComponentCategories));
            DeselectAllComponentsCommand = new RelayCommand(_ => DeselectAll(ComponentCategories));
            SelectAllAdvancedCommand = new RelayCommand(_ => SelectAll(AdvancedCategories));
            DeselectAllAdvancedCommand = new RelayCommand(_ => DeselectAll(AdvancedCategories));

            // MCP commands
            SyncMcpCommand = new AsyncRelayCommand(SyncMcpAsync);
            CheckMcpStatusCommand = new RelayCommand(_ => CheckMcpStatus());
            OpenMcpConfigCommand = new RelayCommand(OpenMcpConfig);

            // Updates commands
            CheckForUpdatesCommand = new AsyncRelayCommand(() => CheckForUpdatesAsync(), () => !_updateBusy);
            DownloadUpdateCommand = new AsyncRelayCommand(DownloadUpdateAsync, () => !_updateBusy && _downloadableRelease != null);

            // Backup commands
            CreateBackupCommand = new AsyncRelayCommand(CreateBackupAsync);
            RefreshBackupsCommand = new RelayCommand(_ => RefreshBackups());
            RestoreBackupCommand = new AsyncRelayCommand(async p => await RestoreBackupAsync(p as BackupSnapshot));
            DeleteBackupCommand = new RelayCommand(DeleteBackup);
            BrowseBackupLocationCommand = new RelayCommand(BrowseBackupLocation);

            // Settings commands
            SaveSettingsCommand = new RelayCommand(SaveSettings);
            BrowseLogLocationCommand = new RelayCommand(BrowseLogLocation);

            // Toast command
            DismissToastCommand = new RelayCommand(DismissToast);

            // Framework server commands (these run indefinitely until cancelled)
            StartDashboardCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("serve", isServer: true));
            StartGraphServerCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("serve-graph", isServer: true));
            StartApiServerCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("serve-api", isServer: true));
            OpenBrowserCommand = new RelayCommand(OpenBrowser);

            // Framework build/utility commands (these complete within timeout)
            RunFrameworkScanCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("scan"));
            RunFrameworkIndexCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("index"));
            RunFrameworkWarmCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("warm"));
            RunFrameworkStatsCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("stats"));
            RunFrameworkGraphCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("graph"));
            RunFrameworkDumpGraphCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("dump-graph"));
            RunFrameworkSessionStatsCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("session-stats"));
            RunFrameworkClearSessionCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("session-clear"));
            CancelFrameworkCommand = new RelayCommand(CancelFramework);

            // Project Runner commands
            BrowseProjectPathCommand = new RelayCommand(BrowseProjectPath);
            RunProjectScanCommand = new AsyncRelayCommand(_ => RunProjectCommandAsync("scan"));
            RunProjectIndexCommand = new AsyncRelayCommand(_ => RunProjectCommandAsync("index"));
            RunProjectWarmCommand = new AsyncRelayCommand(_ => RunProjectCommandAsync("warm"));
            RunProjectStatsCommand = new AsyncRelayCommand(_ => RunProjectCommandAsync("stats"));
            RunProjectGraphCommand = new AsyncRelayCommand(_ => RunProjectCommandAsync("graph"));
            RunProjectAskCommand = new AsyncRelayCommand(_ => RunProjectAskAsync());
            CancelProjectRunnerCommand = new RelayCommand((Action)CancelProjectRunner);
            ClearProjectOutputCommand = new RelayCommand(_ => ProjectRunnerOutput = "");
            Action refreshAction = () => { RefreshDetectedProjects(); };
            RefreshDetectedProjectsCommand = new RelayCommand(refreshAction);

            // Project Cursor Hooks & CLI commands
            InstallVibeCliCommand = new AsyncRelayCommand(_ => InstallVibeCliAsync(forceReinstall: false));
            BrowseHookProjectCommand = new RelayCommand(BrowseHookProject);
            ConfigureProjectHooksCommand = new AsyncRelayCommand(_ => ConfigureProjectHooksAsync(HookProjectPath));
            BatchConfigureProjectHooksCommand = new AsyncRelayCommand(_ => BatchConfigureProjectHooksAsync());
            OpenProjectHooksConfigCommand = new RelayCommand(_ => OpenProjectHooksConfig(HookProjectPath));
            ConfigureSelectedProjectHooksCommand = new AsyncRelayCommand(_ => ConfigureProjectHooksAsync(SelectedProjectPath));

            // Cross-agent commands
            RefreshAgentStatusCommand = new RelayCommand(_ => RefreshAgentStatus());
            InstallForSelectedAgentCommand = new AsyncRelayCommand(_ => InstallForSelectedAgentAsync());
            InstallForAllAgentsCommand = new AsyncRelayCommand(_ => InstallForAllAgentsAsync());
            OpenAgentDocsCommand = new RelayCommand(OpenAgentDocs);
            SelectAllAgentsCommand = new RelayCommand(_ => SetAllAgentsSelected(true));
            DeselectAllAgentsCommand = new RelayCommand(_ => SetAllAgentsSelected(false));
            InstallSelectedAgentsCommand = new AsyncRelayCommand(_ => InstallSelectedAgentsAsync());
            CleanReinstallAllAgentsCommand = new AsyncRelayCommand(_ => CleanReinstallAllAgentsAsync(), _ => !IsInstalling && AvailableAgents.Count > 0);
            UninstallAllAgentsCommand = new AsyncRelayCommand(_ => UninstallAllAgentsAsync(), _ => !IsInstalling && AvailableAgents.Count > 0);
            UninstallAgentCommand = new AsyncRelayCommand(p => UninstallAgentAsync(p as AgentSelectionItem), p => !IsInstalling && p is AgentSelectionItem item && item.IsInstalled);
            SyncSelectedMcpCommand = new AsyncRelayCommand(_ => SyncSelectedMcpAsync());
            OpenAgentFolderCommand = new RelayCommand(OpenAgentFolder);

            // Additive GitHub skill importer and governance utilities
            ValidateGithubSkillCommand = new AsyncRelayCommand(_ => RunGithubImportAsync(dryRun: true));
            ImportGithubSkillCommand = new AsyncRelayCommand(_ => RunGithubImportAsync(dryRun: false));
            RefreshPythonRuntimeCommand = new AsyncRelayCommand(_ => ProbeGithubRuntimeAsync());
            OpenWorkspaceRootCommand = new RelayCommand(_ => OpenDirectory(GithubWorkspaceRoot));
            BrowseWorkspaceRootCommand = new RelayCommand(BrowseWorkspaceRoot);
            OpenGovernanceCommand = new RelayCommand(_ => OpenDirectory(Path.Combine(GithubWorkspaceRoot, "vibe-code-framework", "00-governance", "records")));
            RunGovernanceScanCommand = new AsyncRelayCommand(_ => RunFrameworkCommandAsync("scan"));
            OpenInstallPageCommand = new RelayCommand(_ => NavigateTo(0));
            OpenAgentsPageCommand = new RelayCommand(_ => NavigateTo(1));
            OpenUtilitiesPageCommand = new RelayCommand(_ => NavigateTo(5));
            RunGuidePreflightCommand = new AsyncRelayCommand(_ => RunGuidePreflightAsync());
            ToggleLogCommand = new RelayCommand(_ => IsLogExpanded = !IsLogExpanded);
            ClearLogCommand = new RelayCommand(_ =>
            {
                LogLines.Clear();
                OnPropertyChanged(nameof(LatestLogLine));
            });
            CopyLogCommand = new RelayCommand(CopyLog);
            ClearNavSearchCommand = new RelayCommand(_ => NavSearchText = "");
            GoToPageCommand = new RelayCommand(param =>
            {
                if (param != null && int.TryParse(param.ToString(), out int index))
                    NavigateTo(index);
            });

            // Initialize agents
            InitializeAgents();
            RefreshAgentStatus();
            _ = ProbeGithubRuntimeAsync();

            // Wire Installer events → log panel & progress
            void AppendOperationLog(string msg) => Application.Current?.Dispatcher.Invoke(() =>
            {
                if (string.IsNullOrEmpty(msg)) return;
                LogLines.Add(msg);
                TrimLogLines();
                OnPropertyChanged(nameof(LatestLogLine));
            });
            _installer.LogAppended += AppendOperationLog;
            _backup.LogAppended += AppendOperationLog;
            _installer.ProgressChanged += (val, status) => Application.Current?.Dispatcher.Invoke(() =>
            {
                ProgressValue = val;
                if (!string.IsNullOrEmpty(status))
                    StatusText = status;
            });

            // Wire FrameworkRunner events → log panel
            _framework.LogAppended += msg => Application.Current?.Dispatcher.Invoke(() =>
            {
                if (string.IsNullOrEmpty(msg)) return;
                LogLines.Add(msg);
                TrimLogLines();
            });
            _framework.ProcessExited += code => Application.Current?.Dispatcher.Invoke(() =>
            {
                IsFrameworkRunning = false;
                RunningCommandText = "";
                LogLines.Add($"[FRAMEWORK] Process exited with code {code}");
                TrimLogLines();
            });

            // Wire ProjectRunner events → output panel
            _projectRunner.LogAppended += msg => Application.Current?.Dispatcher.Invoke(() =>
            {
                if (string.IsNullOrEmpty(msg)) return;
                ProjectRunnerOutput += msg + "\n";
            });
            _projectRunner.OutputReceived += output => Application.Current?.Dispatcher.Invoke(() =>
            {
                ProjectRunnerOutput += output + "\n";
            });
            _projectRunner.ProcessExited += code => Application.Current?.Dispatcher.Invoke(() =>
            {
                IsProjectRunnerRunning = false;
                ProjectRunnerOutput += $"\n[PROJECT] Exit code: {code}\n";
            });

            // Initialize data on startup
            ResetSteps();
            SeedChangelog();
            _categoriesLoadTask = LoadCategoriesAsync();
            _ = RunGuidePreflightAsync();
            RefreshBackups();
            LoadThemes();
            RefreshProjectHooksStatus();
        }

        void Browse(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("install.location"),
                InitialDirectory = Directory.Exists(InstallPath) ? InstallPath :
                    Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() == true)
            {
                InstallPath = dialog.FolderName;
                LogLines.Add("Selected: " + InstallPath);
            }
        }

        void NewFolder(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("install.new_folder"),
                InitialDirectory = Directory.Exists(InstallPath) ?
                    Path.GetDirectoryName(InstallPath) :
                    Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() == true)
            {
                var newPath = Path.Combine(dialog.FolderName, ".cursor");
                if (!Directory.Exists(newPath))
                    Directory.CreateDirectory(newPath);
                InstallPath = newPath;
                LogLines.Add("Created: " + newPath);
            }
        }

        public void ApplyAutomation(AutomationArgs args)
        {
            if (!string.IsNullOrWhiteSpace(args.Target))
                InstallPath = Path.GetFullPath(args.Target);
            if (args.SkipCursorCheck)
                SkipCursorCheck = true;
            SuppressDialogs = args.NoDialogs;
            App.Log($"AUTO applied target={InstallPath} skip={SkipCursorCheck} noDialogs={SuppressDialogs}");
        }

        public async Task RunAutomatedInstallAsync()
        {
            App.Log("AUTO waiting categories");
            await _categoriesLoadTask;
            App.Log($"AUTO categories done count={ComponentCategories.Count}");
            await InstallAsync(null);
            App.Log("AUTO install finished");
        }

        async Task InstallAsync(object? _)
        {
            if (IsInstalling) return;
            IsInstalling = true;
            IsComplete = false;
            ProgressValue = 0;
            LogLines.Clear();
            ResetSteps();
            SetActiveStep(1);
            SetStatusKey("log.preparing");

            if (!SkipCursorCheck && !SuppressDialogs && Installer.IsCursorRunning())
            {
                var result = MessageBox.Show(
                    LocalizationService.T("log.cursor_running_msg"),
                    LocalizationService.T("log.cursor_running_title"),
                    MessageBoxButton.YesNo, MessageBoxImage.Warning);
                if (result != MessageBoxResult.Yes)
                {
                    LogLines.Add("Cancelled by user");
                    IsInstalling = false;
                    return;
                }
            }

            try
            {
                var selections = BuildSelections();
                var config = BuildConfig();
                string target = Installer.GetAgentRoot(TargetAgent.Cursor, config.InstallPath);

                if (AutoBackup && Directory.Exists(target))
                {
                    try
                    {
                        LogLines.Add("[BACKUP] pre-install snapshot…");
                        var snapshot = await _backup.CreateBackupAsync(config.InstallPath, _backup.GetBackupDirectory(BackupLocation));
                        RefreshBackups();
                        if (_settings.Current.NotifyOnComplete)
                            _toast.Info(LocalizationService.T("backup.title"),
                                LocalizationService.T("backup.created", snapshot.Created.ToString("HH:mm")));
                    }
                    catch (Exception ex)
                    {
                        LogLines.Add("[BACKUP] skipped: " + ex.Message);
                    }
                }

                LogLines.Add("===========================================");
                LogLines.Add(LocalizationService.T("log.install_header"));
                LogLines.Add("===========================================");
                LogLines.Add(LocalizationService.T("log.install_to", target));

                SetActiveStep(2);
                await _installer.RunInstallationAsync(config, selections);

                SetActiveStep(3);
                IsComplete = true;
                SetStatusKey("log.complete");
                ProgressValue = 100;
                SetActiveStep(4);

                if (_settings.Current.NotifyOnComplete)
                    _toast.Success(
                        LocalizationService.T("msgbox.complete_title"),
                        LocalizationService.T("msgbox.complete_msg", target));

                if (!SuppressDialogs)
                {
                    MessageBox.Show(
                        LocalizationService.T("msgbox.complete_msg", target),
                        LocalizationService.T("msgbox.complete_title"),
                        MessageBoxButton.OK, MessageBoxImage.Information);
                }
            }
            catch (Exception ex)
            {
                LogLines.Add("ERROR: " + ex.Message);
                SetStatusKey("scan_failed");
                SetActiveStep(0);
                if (_settings.Current.NotifyOnError)
                    _toast.Error(
                        LocalizationService.T("msgbox.error_title"),
                        ex.Message);
                if (!SuppressDialogs)
                    MessageBox.Show(ex.Message,
                        LocalizationService.T("msgbox.error_title"),
                        MessageBoxButton.OK, MessageBoxImage.Error);
            }
            finally
            {
                IsInstalling = false;
            }
        }

        void Cancel(object? _)
        {
            if (IsInstalling)
            {
                var result = MessageBox.Show(
                    LocalizationService.T("msgbox.cancel_confirm_msg"),
                    LocalizationService.T("msgbox.cancel_confirm_title"),
                    MessageBoxButton.YesNo, MessageBoxImage.Warning);
                if (result != MessageBoxResult.Yes) return;
            }
            Application.Current.Shutdown();
        }

        SetupConfig BuildConfig() => new SetupConfig
        {
            InstallPath = InstallPath,
            ForceOverwrite = ForceOverwrite,
            CleanInstall = CleanInstall,
            BackupDirectory = BackupLocation,
            SkipCursorCheck = SkipCursorCheck,
            BuildMemory = BuildMemory,
            CompileKnowledge = CompileKnowledge,
            BuildIndex = BuildIndex,
            BuildEmbeddings = BuildEmbeddings,
            PackageFramework = PackageFramework,
            EnablePreScanHook = EnablePreScanHook,
            EnablePostInstallHook = EnablePostInstallHook,
            AutoConfigureProjectHooks = AutoConfigureProjectHooks,
            PreScanScript = PreScanScript,
            PostInstallScript = PostInstallScript,
        };

        List<CategorySelection> BuildSelections()
        {
            var result = new List<CategorySelection>();
            foreach (var cat in ComponentCategories.Concat(AdvancedCategories))
            {
                var sel = new CategorySelection
                {
                    Category = cat.Name,
                    SelectedItems = new HashSet<string>(
                        cat.Items.Where(i => i.IsSelected).Select(i => i.Name),
                        StringComparer.OrdinalIgnoreCase)
                };
                if (ZipScanner.CoreCategories.Contains(cat.Name) && sel.SelectedItems.Count == 0)
                {
                    sel.SelectedItems = new HashSet<string>(
                        cat.Items.Select(i => i.Name), StringComparer.OrdinalIgnoreCase);
                }
                result.Add(sel);
            }
            return result;
        }

        void SelectAll(IEnumerable<SetupCategory> cats)
        {
            foreach (var cat in cats)
                if (!cat.IsCore)
                    cat.SelectAll(true);
        }

        void DeselectAll(IEnumerable<SetupCategory> cats)
        {
            foreach (var cat in cats)
                if (!cat.IsCore)
                    cat.SelectAll(false);
        }

        async Task LoadCategoriesAsync()
        {
            try
            {
                string zipPath = ZipScanner.FindZipPath();
                if (zipPath == null)
                {
                    LogLines.Add("ERROR: " + LocalizationService.T("scan_archive_not_found"));
                    LogLines.Add(LocalizationService.T("place_zip_hint"));
                    return;
                }

                SetStatusKey("scanning");
                LogLines.Add("Scanning: " + zipPath);

                var items = await Task.Run(() => ZipScanner.ScanCategories(zipPath));

                // Extract descriptions in background, then update UI
                await Task.Run(() =>
                {
                    var compCats = new[] { "rules", "skills", "agents", "commands", "hooks", "knowledge" };
                    foreach (var catName in compCats)
                        PrepareCategory(catName, items, ComponentCategories);

                    var advCats = new[] { "prompts", "references", "workflows", "templates", "memory", "scripts" };
                    foreach (var catName in advCats)
                        PrepareCategory(catName, items, AdvancedCategories);
                });

                UpdateSummary();
                SetStatusKey("ready_to_install");
                LogLines.Add(LocalizationService.T("scanned_log", items.Count));
            }
            catch (Exception ex)
            {
                SetStatusKey("scan_failed");
                LogLines.Add($"[SCAN] ERROR: {ex.Message}");
            }
        }

        void NavigateTo(int index)
        {
            if (HasNavSearch)
                NavSearchText = "";
            SelectedNavIndex = index;
            LogLines.Add($"[NAV] Opened setup step {index + 1}");
        }

        void ApplyNavFilter()
        {
            string query = NavSearchText.Trim();
            FilteredNavItems.Clear();
            foreach (var item in NavItems)
            {
                if (query.Length == 0 ||
                    item.Title.IndexOf(query, StringComparison.OrdinalIgnoreCase) >= 0 ||
                    item.Shortcut.IndexOf(query, StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    FilteredNavItems.Add(item);
                }
            }
            OnPropertyChanged(nameof(HasVisibleNavItems));
            var current = NavItems.FirstOrDefault(item => item.Index == _selectedNavIndex);
            if (current != null && FilteredNavItems.Contains(current) && !ReferenceEquals(_selectedNavItem, current))
                SelectedNavItem = current;
        }

        void CopyLog(object? _)
        {
            try
            {
                var lines = new List<string>
                {
                    $"VibeCode Enterprise Framework {VersionChip}",
                    $"Target: {InstallPath}",
                    $"Vibe Coder: {SelectedAgent?.DisplayName ?? "unknown"}",
                    $"Status: {StatusText}",
                    "",
                };
                lines.AddRange(LogLines);
                Clipboard.SetText(string.Join(Environment.NewLine, lines));
                _toast.Success(LocalizationService.T("log.title"), LocalizationService.T("log.copied"));
            }
            catch (Exception ex)
            {
                _toast.Error(LocalizationService.T("log.title"), ex.Message);
            }
        }

        async Task RunGuidePreflightAsync()
        {
            GuidePreflightStatus = LocalizationService.T("guide.preflight.running");
            try
            {
                var zipPath = ZipScanner.FindZipPath();
                if (string.IsNullOrWhiteSpace(zipPath) || !File.Exists(zipPath))
                {
                    GuidePreflightStatus = LocalizationService.T("guide.preflight.blocked");
                    LogLines.Add("[GUIDE] BLOCKED: framework archive not found.");
                    return;
                }

                var items = await Task.Run(() => ZipScanner.ScanCategories(zipPath));
                var total = items.Values.Sum(group => group.Count);
                GuidePreflightStatus = LocalizationService.T("guide.preflight.ready", total);
                LogLines.Add($"[GUIDE] Preflight PASS: archive ready, {total} category item(s) discovered.");
            }
            catch (Exception ex)
            {
                GuidePreflightStatus = LocalizationService.T("guide.preflight.error");
                LogLines.Add($"[GUIDE] Preflight ERROR: {ex.Message}");
            }
        }

        void PrepareCategory(string catName, Dictionary<string, List<string>> items, ObservableCollection<SetupCategory> target)
        {
            var cat = new SetupCategory
            {
                Name = catName,
                IsCore = ZipScanner.CoreCategories.Contains(catName),
                IsExpanded = true
            };

            if (items.TryGetValue(catName, out var groups))
            {
                string zipPath = ZipScanner.FindZipPath();
                int idx = 1;
                foreach (var group in groups.OrderBy(g => g, StringComparer.OrdinalIgnoreCase))
                {
                    string desc = zipPath != null
                        ? ZipScanner.ExtractDescription(zipPath, catName, group) : "";
                    cat.Items.Add(new SetupItem
                    {
                        Index = idx++,
                        Name = group,
                        Description = desc,
                        IsSelected = true
                    });
                }
            }

            cat.PropertyChanged += (_, e) =>
            {
                if (e.PropertyName == nameof(SetupCategory.SelectedCount))
                    UpdateSummary();
            };

            cat.UpdateSelection();
            Application.Current?.Dispatcher.Invoke(() => target.Add(cat));
        }

        void UpdateSummary()
        {
            int total = ComponentCategories.Sum(c => c.TotalCount) + AdvancedCategories.Sum(c => c.TotalCount);
            int selected = ComponentCategories.Sum(c => c.SelectedCount) + AdvancedCategories.Sum(c => c.SelectedCount);
            SummaryText = LocalizationService.T("summary.components", selected, total);
        }

        // ============ MCP Sync ============
        async Task SyncMcpAsync()
        {
            SetStatusKey("scanning");
            var agent = SelectedAgent?.Agent ?? CursorSetupWpf.Services.TargetAgent.Cursor;
            var (success, message) = await _installer.SyncMcpConfigAsync(InstallPath, agent);
            if (success)
            {
                var (hooksOk, hooksMsg) = await _installer.SyncHooksConfigAsync(InstallPath, agent);
                LogLines.Add(hooksOk ? "[HOOKS] " + hooksMsg : "[HOOKS] WARN: " + hooksMsg);

                var (rulesOk, rulesMsg) = await _installer.SyncRulesConfigAsync(InstallPath, agent);
                LogLines.Add(rulesOk ? "[RULES] " + rulesMsg : "[RULES] WARN: " + rulesMsg);

                _toast.Success(LocalizationService.T("mcp.title"),
                    LocalizationService.T("mcp.sync_success", McpCatalog.Count));
                LogLines.Add("[MCP] " + message);
            }
            else
            {
                _toast.Error(LocalizationService.T("mcp.title"),
                    LocalizationService.T("mcp.sync_failed", message));
            }
            CheckMcpStatus();
        }

        Task CheckMcpStatusAsync()
        {
            CheckMcpStatus();
            return Task.CompletedTask;
        }

        void CheckMcpStatus()
        {
            var agent = SelectedAgent?.Agent ?? CursorSetupWpf.Services.TargetAgent.Cursor;
            var statuses = _installer.GetMcpStatus(agent);
            var tools = _installer.GetMcpTools();
            Application.Current?.Dispatcher.Invoke(() =>
            {
                McpServers.Clear();
                foreach (var s in statuses) McpServers.Add(s);
                McpTools.Clear();
                foreach (var t in tools) McpTools.Add(t);
                OnPropertyChanged(nameof(InstalledCount));
                OnPropertyChanged(nameof(TotalCount));
                OnPropertyChanged(nameof(McpConfigPathLabel));
                OnPropertyChanged(nameof(McpLastSyncLabel));
            });
        }

        void OpenMcpConfig(object? arg)
        {
            var agent = SelectedAgent?.Agent ?? CursorSetupWpf.Services.TargetAgent.Cursor;
            string path = arg as string ?? Installer.GetMcpConfigPath(agent);
            try
            {
                if (File.Exists(path))
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = path,
                        UseShellExecute = true,
                    });
                    _toast.Info(LocalizationService.T("mcp.title"),
                        LocalizationService.T("mcp.opening_config"));
                }
                else
                {
                    _toast.Warning(LocalizationService.T("mcp.title"),
                        LocalizationService.T("mcp.not_installed"));
                }
            }
            catch (Exception ex)
            {
                _toast.Error(LocalizationService.T("mcp.title"), ex.Message);
            }
        }

        // ============ Updates ============
        internal Task CheckForManagedUpdatesOnStartupAsync() =>
            _managedUpdates.IsManagedInstall ? CheckForUpdatesAsync(automatic: true) : Task.CompletedTask;

        async Task CheckForUpdatesAsync(bool automatic = false)
        {
            if (_updateBusy) return;
            SetUpdateBusy(true);
            SetUpdateStatus("updates.checking");
            _downloadableRelease = null;
            HasUpdate = false;
            LatestVersion = "—";

            try
            {
                if (_managedUpdates.IsManagedInstall)
                {
                    string? staged = await _managedUpdates.StageUpdateAsync(version =>
                    {
                        LatestVersion = "v" + version;
                        SetUpdateStatus("updates.managed_downloading");
                    });
                    LastChecked = DateTime.Now;
                    if (staged != null)
                    {
                        LatestVersion = "v" + staged;
                        SetUpdateStatus("updates.managed_ready");
                        App.Log($"UPDATE staged v{staged} for next startup");
                        _toast.Info(LocalizationService.T("updates.title"), LocalizationService.T("updates.managed_ready"));
                    }
                    else
                    {
                        SetUpdateStatus("updates.up_to_date");
                    }
                    return;
                }

                var release = await _releases.GetLatestAsync();
                LastChecked = DateTime.Now;
                if (release == null)
                {
                    SetUpdateStatus("updates.no_release");
                    return;
                }

                LatestVersion = release.Tag;
                if (!release.IsNewerThan(RunningVersion))
                {
                    SetUpdateStatus("updates.up_to_date");
                    return;
                }

                if (!release.CanDownload)
                {
                    SetUpdateStatus("updates.missing_assets");
                    return;
                }

                _downloadableRelease = release;
                HasUpdate = true;
                SetUpdateStatus("updates.update_available");
            }
            catch (Exception ex)
            {
                SetUpdateStatus("updates.check_error");
                App.Log($"UPDATE check or download failed: {ex.Message}");
                if (!automatic)
                    _toast.Error(LocalizationService.T("updates.title"),
                        LocalizationService.T("updates.check_failed", ex.Message));
            }
            finally
            {
                SetUpdateBusy(false);
            }
        }

        // ============ Framework Tools ============
        async Task RunFrameworkCommandAsync(string command, bool isServer = false)
        {
            if (IsFrameworkRunning)
            {
                _toast.Warning(FrameworkTitle, LocalizationService.T("framework.running_note"));
                return;
            }

            IsFrameworkRunning = true;
            RunningCommandText = $"{FrameworkRunningText} {command}";

            try
            {
                // Server commands run indefinitely, others complete within timeout
                int timeout = isServer ? 0 : 60;
                await _framework.RunCommandAsync(command, InstallPath, timeout);
            }
            catch (Exception ex)
            {
                _toast.Error(FrameworkTitle, ex.Message);
                LogLines.Add("[FRAMEWORK] Error: " + ex.Message);
            }
            finally
            {
                // Servers (timeout=0) reset IsFrameworkRunning only via CancelFramework /
                // ProcessExited. Short-running commands finish and flip the flag here.
                if (!isServer)
                {
                    IsFrameworkRunning = false;
                    RunningCommandText = "";
                }
            }
        }

        void TrimLogLines()
        {
            const int MaxLines = 500;
            if (LogLines.Count > MaxLines)
            {
                Application.Current?.Dispatcher.Invoke(() =>
                {
                    while (LogLines.Count > MaxLines)
                        LogLines.RemoveAt(0);
                });
            }
        }

        async Task DownloadUpdateAsync()
        {
            if (_updateBusy || _downloadableRelease is not { } release) return;
            SetUpdateBusy(true);
            try
            {
                var dialog = new Microsoft.Win32.OpenFolderDialog
                {
                    Title = LocalizationService.T("updates.download_folder"),
                };
                if (dialog.ShowDialog() != true) return;

                SetUpdateStatus("updates.downloading");
                string folder = await _releases.DownloadAsync(release, dialog.FolderName);
                SetUpdateStatus("updates.download_complete");
                _toast.Success(LocalizationService.T("updates.title"),
                    LocalizationService.T("updates.download_saved", folder));
            }
            catch (Exception ex)
            {
                SetUpdateStatus("updates.download_error");
                _toast.Error(LocalizationService.T("updates.title"),
                    LocalizationService.T("updates.download_failed", ex.Message));
            }
            finally
            {
                SetUpdateBusy(false);
            }
        }

        void SeedChangelog()
        {
            ChangelogEntries.Clear();
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.11.0",
                Date = new DateTime(2026, 11, 26),
                Description = "Standardized YAML frontmatter format & stripped UTF-8 BOM across all framework skills; updated file-ops, Pinterest, and Google Flow MCP integrations; hardened packaging integrity."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.10.0",
                Date = new DateTime(2026, 11, 25),
                Description = "Added enterprise AI chatbot, web reasoning, and project audit skills; synced MCP template/codegraph registration; refreshed installer packaging with accurate archive metadata."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.9.0",
                Date = new DateTime(2026, 11, 25),
                Description = "Repaired MCP registrations: codegraph now uses the local vibe framework server, stale 1devtool entry removed, and shared MCP template keeps both changes for future installs."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.8.0",
                Date = new DateTime(2026, 11, 25),
                Description = "Polished setup UX: searchable/grouped navigation with keyboard shortcuts, package readiness card, and copy/clear diagnostics in the operational log."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.7.0",
                Date = new DateTime(2026, 11, 25),
                Description = "Repaired MCP packaging and registration: Pinterest and file-ops scripts, REA fallback, Playwright browser MCP, and safe skip for missing claude-mem entrypoints."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.6.0",
                Date = new DateTime(2026, 11, 16),
                Description = "Renamed setup project to vibe-setup-gui-wpf, integrated claude-mem persistent memory MCP server & SQLite FTS5 search, synced Superpowers TDD/Systematic Debugging rules."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.5.0",
                Date = new DateTime(2026, 10, 13),
                Description = "Integrated REA (Reverse Engineer Anything v6.4.0) CLI & MCP, sec_reverse-engineer-anything skill, /rea & /reverse commands."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.4.0",
                Date = new DateTime(2026, 10, 10),
                Description = "Multi-agent Vibe Coder Hub, safe additive skill import, governance records, and operational diagnostics."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.3.0",
                Date = new DateTime(2026, 7, 22),
                Description = "MCP server sync, glassmorphic UI, toast notifications and tabbed navigation."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.2.0",
                Date = new DateTime(2026, 5, 12),
                Description = "Embeddings builder, multi-language vi/en and modernized indigo theme."
            });
            ChangelogEntries.Add(new ChangelogEntry
            {
                Version = "v4.1.0",
                Date = new DateTime(2026, 3, 1),
                Description = "Hooks page, knowledge compiler and pre-scan validator."
            });
        }

        // ============ Backup ============
        async Task CreateBackupAsync()
        {
            try
            {
                var snap = await _backup.CreateBackupAsync(InstallPath, _backup.GetBackupDirectory(BackupLocation));
                RefreshBackups();
                _toast.Success(LocalizationService.T("backup.title"),
                    LocalizationService.T("backup.created", snap.Created.ToString("HH:mm")));
            }
            catch (Exception ex)
            {
                _toast.Error(LocalizationService.T("backup.title"), ex.Message);
            }
        }

        void RefreshBackups()
        {
            Backups.Clear();
            foreach (var b in _backup.ListBackups(_backup.GetBackupDirectory(BackupLocation)))
                Backups.Add(b);
            OnPropertyChanged(nameof(HasNoBackups));
        }

        void LoadThemes()
        {
            AvailableThemes.Clear();
            AvailableThemes.Add(new ThemeItem { Code = "Indigo", DisplayName = "Indigo" });
            AvailableThemes.Add(new ThemeItem { Code = "Slate", DisplayName = "Slate" });
            AvailableThemes.Add(new ThemeItem { Code = "Emerald", DisplayName = "Emerald" });
            AvailableThemes.Add(new ThemeItem { Code = "Rose", DisplayName = "Rose" });

            // Set default selection
            _selectedTheme = AvailableThemes.FirstOrDefault(t => t.Code == _settings.Current.Theme)
                ?? AvailableThemes.First();
            OnPropertyChanged(nameof(SelectedTheme));
        }

        async Task RestoreBackupAsync(BackupSnapshot? snapshot)
        {
            if (snapshot == null) return;

            try
            {
                string installPath = InstallPath;
                string target = Installer.GetAgentRoot(TargetAgent.Cursor, installPath);
                var confirm = MessageBox.Show(
                    LocalizationService.T("backup.restore_confirm_msg", target),
                    LocalizationService.T("backup.restore_confirm_title"),
                    MessageBoxButton.YesNo, MessageBoxImage.Question);
                if (confirm != MessageBoxResult.Yes) return;

                bool ok = await _backup.RestoreBackupAsync(snapshot, installPath);
                if (ok)
                    _toast.Success(LocalizationService.T("backup.title"),
                        LocalizationService.T("backup.restored"));
                else
                    _toast.Error(LocalizationService.T("backup.title"),
                        LocalizationService.T("backup.restore_failed"));
            }
            catch (Exception ex)
            {
                _toast.Error(LocalizationService.T("backup.title"), ex.Message);
            }
        }

        void DeleteBackup(object? arg)
        {
            if (arg is not BackupSnapshot snap) return;
            var confirm = MessageBox.Show(
                LocalizationService.T("backup.delete_confirm_msg"),
                LocalizationService.T("backup.delete_confirm_title"),
                MessageBoxButton.YesNo, MessageBoxImage.Question);
            if (confirm != MessageBoxResult.Yes) return;
            if (_backup.DeleteBackup(snap))
                RefreshBackups();
        }

        void BrowseBackupLocation(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("backup.location"),
                InitialDirectory = Directory.Exists(BackupLocation) ? BackupLocation :
                    Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() == true)
                BackupLocation = dialog.FolderName;
        }

        // ============ Settings ============
        void SaveSettings(object? _)
        {
            try
            {
                _settings.Current.Theme = SelectedTheme?.Code ?? "Indigo";
                _settings.Current.BackupLocation = BackupLocation;
                _settings.Current.AutoBackupBeforeInstall = AutoBackup;
                _settings.Current.DefaultInstallPath = InstallPath;
                _settings.Save();
                _toast.Success(LocalizationService.T("settings.title"),
                    LocalizationService.T("settings.saved"));
            }
            catch (Exception ex)
            {
                _toast.Error(LocalizationService.T("settings.title"), ex.Message);
            }
        }

        void BrowseLogLocation(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("settings.log_path"),
                InitialDirectory = Directory.Exists(LogFileLocation) ? Path.GetDirectoryName(LogFileLocation) :
                    Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() == true)
                LogFileLocation = Path.Combine(dialog.FolderName, "setup.log");
        }

        void RefreshStrings()
        {
            // Re-initialize all localized strings from current culture
            InitLocalizedStrings();
            
            // Notify UI for dynamic properties
            OnPropertyChanged(nameof(VersionChip));
            OnPropertyChanged(nameof(SelectedNavIndex));
            OnPropertyChanged(nameof(InstallSurfaceHint));
            foreach (var nav in NavItems)
                nav.RefreshTitle();
            ApplyNavFilter();
            OnPropertyChanged(nameof(NavSearchPlaceholder));
            OnPropertyChanged(nameof(NavNoResults));
            OnPropertyChanged(nameof(NavClearSearchLabel));
            OnPropertyChanged(nameof(GuidePreflightActionLabel));
            OnPropertyChanged(nameof(CanInstall));
            OnPropertyChanged(nameof(StatusText));
            OnPropertyChanged(nameof(SummaryText));
            OnPropertyChanged(nameof(McpConfigPathLabel));
            OnPropertyChanged(nameof(LastCheckedLabel));
            OnPropertyChanged(nameof(UpdateStatusText));
            OnPropertyChanged(nameof(HasNoBackups));
            OnPropertyChanged(nameof(InstallForAllAgentsLabel));
            OnPropertyChanged(nameof(McpLastSyncLabel));
            OnPropertyChanged(nameof(LogToggleButtonText));
            OnPropertyChanged(nameof(LogCopyLabel));
            OnPropertyChanged(nameof(LogClearLabel));
            OnPropertyChanged(nameof(LatestLogLine));
            
            // Refresh all bound UI elements
            OnPropertyChanged(string.Empty);
        }

        void DismissToast(object? arg)
        {
            if (arg is ToastNotification toast)
                _toast.Dismiss(toast);
        }

        void OpenBrowser(object? url)
        {
            if (url is string uri && !string.IsNullOrWhiteSpace(uri))
            {
                LogLines.Add($"[BROWSER] Opening: {uri}");
                try
                {
                    // Try direct URL launch first
                    var psi = new ProcessStartInfo
                    {
                        FileName = uri,
                        UseShellExecute = true
                    };
                    Process.Start(psi);
                    LogLines.Add("[BROWSER] Launched successfully");
                }
                catch (Exception ex)
                {
                    var errorMsg = $"[BROWSER] Error: {ex.Message}";
                    LogLines.Add(errorMsg);
                    _toast.Error(FrameworkTitle, $"Cannot open browser: {ex.Message}");
                }
            }
            else
            {
                LogLines.Add($"[BROWSER] Invalid URL: '{url}'");
            }
        }

        void CancelFramework(object? _)
        {
            _framework.Cancel();
            // Wait for the killed process to exit so IsFrameworkRunning can flip back
            // and the server card shows the right state. Bounded wait to avoid hanging.
            _framework.WaitForExit(TimeSpan.FromSeconds(5));
            IsFrameworkRunning = false;
            RunningCommandText = "";
        }

        // ============ Project Runner ============
        void BrowseProjectPath(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("project_runner.select_project"),
                InitialDirectory = Directory.Exists(SelectedProjectPath) ? SelectedProjectPath :
                    Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() == true)
            {
                SelectedProjectPath = dialog.FolderName;
                LogLines.Add("[PROJECT] Selected: " + SelectedProjectPath);
            }
        }

        // ============ Project Cursor Hooks & CLI Auto-Setup ============
        void RefreshProjectHooksStatus()
        {
            var cli = ProjectHooksService.CheckVibeCliStatus(InstallPath);
            VibeCliStatusText = cli.IsInstalled
                ? LocalizationService.T("hooks.cli_installed", cli.ExecutablePath ?? "vibe-framework")
                : LocalizationService.T("hooks.cli_missing");

            HookProjectStatusText = FormatHooksStatus(HookProjectPath);
            SelectedProjectHooksStatusText = FormatHooksStatus(SelectedProjectPath);
        }

        static string FormatHooksStatus(string path)
        {
            if (string.IsNullOrWhiteSpace(path))
                return LocalizationService.T("hooks.status_select_project");

            var status = ProjectHooksService.CheckProjectHooksStatus(path);
            if (status.IsConfigured)
                return LocalizationService.T("hooks.status_configured");
            if (status.Exists && (status.HasAfterAgentResponse || status.HasPreCompact))
                return LocalizationService.T("hooks.status_partial");
            return LocalizationService.T("hooks.status_missing");
        }

        void BrowseHookProject(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("hooks.target_project_label"),
                InitialDirectory = Directory.Exists(HookProjectPath)
                    ? HookProjectPath
                    : (Directory.Exists(SelectedProjectPath)
                        ? SelectedProjectPath
                        : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile))
            };
            if (dialog.ShowDialog() == true)
            {
                HookProjectPath = dialog.FolderName;
                LogLines.Add("[HOOKS] Selected project: " + HookProjectPath);
            }
        }

        async Task InstallVibeCliAsync(bool forceReinstall)
        {
            if (IsHookBusy) return;
            IsHookBusy = true;
            try
            {
                var (ok, msg) = await ProjectHooksService.EnsureVibeCliInstalledAsync(
                    InstallPath,
                    forceReinstall,
                    line => Application.Current?.Dispatcher.Invoke(() =>
                    {
                        LogLines.Add(line);
                        TrimLogLines();
                    }));

                RefreshProjectHooksStatus();
                if (ok)
                    _toast.Success(HooksPageTitle, msg);
                else
                    _toast.Warning(HooksPageTitle, msg);
            }
            finally
            {
                IsHookBusy = false;
            }
        }

        async Task ConfigureProjectHooksAsync(string? targetPath)
        {
            if (IsHookBusy) return;
            if (string.IsNullOrWhiteSpace(targetPath))
            {
                _toast.Warning(HooksPageTitle, LocalizationService.T("hooks.status_select_project"));
                return;
            }

            IsHookBusy = true;
            try
            {
                var (cliOk, cliMsg) = await ProjectHooksService.EnsureVibeCliInstalledAsync(
                    InstallPath,
                    forceReinstall: false,
                    line => Application.Current?.Dispatcher.Invoke(() =>
                    {
                        LogLines.Add(line);
                        TrimLogLines();
                    }));
                if (!cliOk)
                    LogLines.Add("[CLI] WARN: " + cliMsg);

                var result = await Task.Run(() => ProjectHooksService.ConfigureProjectHooks(targetPath));
                LogLines.Add(result.Success ? "[HOOKS] " + result.Message : "[HOOKS] WARN: " + result.Message);
                RefreshProjectHooksStatus();

                if (result.Success)
                    _toast.Success(HooksPageTitle, LocalizationService.T("hooks.configure_done", result.ConfigPath));
                else
                    _toast.Error(HooksPageTitle, LocalizationService.T("hooks.configure_failed", result.Message));
            }
            finally
            {
                IsHookBusy = false;
            }
        }

        async Task BatchConfigureProjectHooksAsync()
        {
            if (IsHookBusy) return;

            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = LocalizationService.T("hooks.batch_title"),
                Multiselect = true,
                InitialDirectory = Directory.Exists(HookProjectPath)
                    ? HookProjectPath
                    : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() != true || dialog.FolderNames.Length == 0)
                return;

            IsHookBusy = true;
            try
            {
                var (cliOk, cliMsg) = await ProjectHooksService.EnsureVibeCliInstalledAsync(
                    InstallPath,
                    forceReinstall: false,
                    line => Application.Current?.Dispatcher.Invoke(() =>
                    {
                        LogLines.Add(line);
                        TrimLogLines();
                    }));
                if (!cliOk)
                    LogLines.Add("[CLI] WARN: " + cliMsg);

                var results = await Task.Run(() => ProjectHooksService.ConfigureProjects(dialog.FolderNames));
                foreach (var r in results)
                    LogLines.Add(r.Success ? "[HOOKS] " + r.Message : "[HOOKS] WARN: " + r.Message);

                if (results.Count > 0)
                    HookProjectPath = results[0].ProjectPath;

                RefreshProjectHooksStatus();
                int okCount = results.Count(r => r.Success);
                string summary = LocalizationService.T("hooks.batch_done", okCount, results.Count);
                if (okCount == results.Count)
                    _toast.Success(HooksPageTitle, summary);
                else
                    _toast.Warning(HooksPageTitle, summary);
            }
            finally
            {
                IsHookBusy = false;
            }
        }

        void OpenProjectHooksConfig(string? targetPath)
        {
            if (string.IsNullOrWhiteSpace(targetPath))
            {
                _toast.Warning(HooksPageTitle, LocalizationService.T("hooks.status_select_project"));
                return;
            }

            string configPath = ProjectHooksService.GetProjectHooksConfigPath(targetPath);
            try
            {
                if (File.Exists(configPath))
                {
                    Process.Start(new ProcessStartInfo { FileName = configPath, UseShellExecute = true });
                }
                else
                {
                    _toast.Info(HooksPageTitle, LocalizationService.T("hooks.status_missing"));
                }
            }
            catch (Exception ex)
            {
                _toast.Error(HooksPageTitle, ex.Message);
            }
        }

        async Task RunProjectCommandAsync(string command)
        {
            if (IsProjectRunnerRunning)
            {
                _toast.Warning(ProjectRunnerTitle, LocalizationService.T("framework.running_note"));
                return;
            }

            if (string.IsNullOrWhiteSpace(SelectedProjectPath))
            {
                _toast.Warning(ProjectRunnerTitle, LocalizationService.T("project_runner.no_project_selected"));
                return;
            }

            IsProjectRunnerRunning = true;
            ProjectRunnerOutput = "";

            try
            {
                await _projectRunner.RunCommandAsync(command, SelectedProjectPath);
            }
            catch (Exception ex)
            {
                _toast.Error(ProjectRunnerTitle, ex.Message);
                LogLines.Add("[PROJECT ERROR] " + ex.Message);
            }
            finally
            {
                IsProjectRunnerRunning = false;
            }
        }

        async Task RunProjectAskAsync()
        {
            if (IsProjectRunnerRunning)
            {
                _toast.Warning(ProjectRunnerTitle, LocalizationService.T("framework.running_note"));
                return;
            }

            if (string.IsNullOrWhiteSpace(SelectedProjectPath))
            {
                _toast.Warning(ProjectRunnerTitle, LocalizationService.T("project_runner.no_project_selected"));
                return;
            }

            if (string.IsNullOrWhiteSpace(ProjectRunnerAskRequest))
            {
                _toast.Warning(ProjectRunnerTitle, LocalizationService.T("project_runner.ask_placeholder"));
                return;
            }

            IsProjectRunnerRunning = true;
            ProjectRunnerOutput = "";

            try
            {
                await _projectRunner.RunAskAsync(ProjectRunnerAskRequest, SelectedProjectPath);
            }
            catch (Exception ex)
            {
                _toast.Error(ProjectRunnerTitle, ex.Message);
                LogLines.Add("[PROJECT ERROR] " + ex.Message);
            }
            finally
            {
                IsProjectRunnerRunning = false;
            }
        }

        void CancelProjectRunner(object? _)
        {
            _projectRunner.Cancel();
            _projectRunner.WaitForExit(TimeSpan.FromSeconds(5));
            IsProjectRunnerRunning = false;
        }

        // ─── Cross-Agent Methods ─────────────────────────────────────────

        void InitializeAgents()
        {
            AvailableAgents.Clear();
            foreach (var config in Installer.GetAgentCatalog())
            {
                AvailableAgents.Add(new AgentSelectionItem
                {
                    Agent = config.Agent,
                    DisplayName = config.Name,
                    GatePrefix = config.GatePrefix,
                    SkillsPath = config.SkillsPath,
                    InstallUrl = config.InstallUrl,
                    SupportsMcp = config.SupportsMcp,
                    SupportsRules = config.SupportsRules,
                });
            }

            // Select detected agent or default to Cursor
            var detected = Installer.DetectCurrentAgent();
            var selected = AvailableAgents.FirstOrDefault(a => a.Agent == detected)
                ?? AvailableAgents.First();
            _selectedAgent = selected;
            foreach (var agent in AvailableAgents)
                agent.IsSelected = agent.Agent == detected;
        }

        void RefreshAgentStatus()
        {
            var statuses = _installer.GetAgentInstallationStatus(InstallPath);
            Application.Current?.Dispatcher.Invoke(() =>
            {
                AgentStatuses.Clear();
                foreach (var (agent, installed, path) in statuses)
                {
                    var config = Installer.GetAgentConfig(agent);
                    AgentStatuses.Add(new AgentStatusItem
                    {
                        Agent = agent,
                        DisplayName = config?.Name ?? agent.ToString(),
                        IsInstalled = installed,
                        InstallPath = path,
                    });
                    var selection = AvailableAgents.FirstOrDefault(a => a.Agent == agent);
                    if (selection != null)
                    {
                        selection.IsInstalled = installed;
                        selection.InstallPath = path;
                    }
                }
                OnPropertyChanged(nameof(InstalledAgentCount));
                OnPropertyChanged(nameof(SelectedAgentCount));
                OnPropertyChanged(nameof(AgentFleetSummary));
            });
        }

        void RefreshDetectedProjects()
        {
            DetectedProjects.Clear();
            var projects = ProjectRunner.DetectProjects(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
            foreach (var p in projects)
                DetectedProjects.Add(p);
            if (DetectedProjects.Count == 0)
                DetectedProjects.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".cursor"));
        }

        async Task InstallForSelectedAgentAsync()
        {
            if (SelectedAgent == null) return;
            var (success, message) = await _installer.InstallForAgentAsync(
                SelectedAgent.Agent, InstallPath, BuildConfig(), BuildSelections());
            if (success)
            {
                _toast.Success(LocalizationService.T("agent.title"),
                    LocalizationService.T("agent.install_success", SelectedAgent.DisplayName));
            }
            else
            {
                _toast.Error(LocalizationService.T("agent.title"),
                    LocalizationService.T("agent.install_failed", message));
            }
            RefreshAgentStatus();
        }

        async Task InstallForAllAgentsAsync()
        {
            var (success, message) = await _installer.InstallForAllAgentsAsync(
                InstallPath, BuildConfig(), BuildSelections());
            if (success)
            {
                _toast.Success(LocalizationService.T("agent.title"),
                    LocalizationService.T("agent.all_agents_success"));
            }
            else
            {
                _toast.Warning(LocalizationService.T("agent.title"),
                    LocalizationService.T("agent.all_agents_partial", message));
            }
            RefreshAgentStatus();
        }

        void OpenAgentDocs(object? param)
        {
            if (param is string url && !string.IsNullOrWhiteSpace(url))
            {
                try
                {
                    Process.Start(new ProcessStartInfo { FileName = url, UseShellExecute = true });
                }
                catch { }
            }
            else if (SelectedAgent != null && !string.IsNullOrWhiteSpace(SelectedAgent.InstallUrl))
            {
                try
                {
                    Process.Start(new ProcessStartInfo { FileName = SelectedAgent.InstallUrl, UseShellExecute = true });
                }
                catch { }
            }
        }

        void SetAllAgentsSelected(bool selected)
        {
            foreach (var agent in AvailableAgents) agent.IsSelected = selected;
            OnPropertyChanged(nameof(SelectedAgentCount));
            OnPropertyChanged(nameof(AgentFleetSummary));
        }

        async Task InstallSelectedAgentsAsync()
        {
            var selected = AvailableAgents.Where(a => a.IsSelected).ToList();
            if (selected.Count == 0)
            {
                _toast.Warning(AgentTitle, "Select at least one Vibe Coder before installing.");
                return;
            }

            var failures = new List<string>();
            foreach (var agent in selected)
            {
                var result = await _installer.InstallForAgentAsync(
                    agent.Agent, InstallPath, BuildConfig(), BuildSelections());
                if (!result.Success) failures.Add($"{agent.DisplayName}: {result.Message}");
            }

            RefreshAgentStatus();
            if (failures.Count == 0)
                _toast.Success(AgentTitle, $"Installed for {selected.Count} selected Vibe Coder(s).");
            else
                _toast.Warning(AgentTitle, $"Completed with {failures.Count} failure(s): {string.Join(" | ", failures)}");
        }

        public async Task CleanReinstallAllAgentsAsync()
        {
            if (AvailableAgents.Count == 0)
            {
                _toast.Warning(AgentTitle, "No Vibe Coders available.");
                return;
            }

            if (!SuppressDialogs)
            {
                var confirm = MessageBox.Show(
                    LocalizationService.T("agent.clean_reinstall_confirm_msg", AvailableAgents.Count),
                    LocalizationService.T("agent.clean_reinstall_confirm_title"),
                    MessageBoxButton.YesNo,
                    MessageBoxImage.Warning);
                if (confirm != MessageBoxResult.Yes) return;
            }

            SetAllAgentsSelected(true);
            var config = BuildConfig();
            config.CleanInstall = true;
            config.ForceOverwrite = true;
            var selections = BuildSelections();

            IsInstalling = true;
            var failures = new List<string>();
            try
            {
                foreach (var agent in AvailableAgents)
                {
                    var result = await _installer.InstallForAgentAsync(
                        agent.Agent, InstallPath, config, selections);
                    if (!result.Success) failures.Add($"{agent.DisplayName}: {result.Message}");
                }
            }
            finally
            {
                IsInstalling = false;
            }

            RefreshAgentStatus();
            CheckMcpStatus();
            RefreshBackups();
            if (failures.Count == 0)
                _toast.Success(AgentTitle, $"Clean reinstalled all {AvailableAgents.Count} Vibe Coder(s).");
            else
                _toast.Warning(AgentTitle, $"Completed with {failures.Count} failure(s): {string.Join(" | ", failures)}");
        }

        public async Task UninstallAllAgentsAsync()
        {
            if (AvailableAgents.Count == 0)
            {
                _toast.Warning(AgentTitle, "No Vibe Coders available.");
                return;
            }

            if (!SuppressDialogs)
            {
                var confirm = MessageBox.Show(
                    LocalizationService.T("agent.uninstall_all_confirm_msg", AvailableAgents.Count),
                    LocalizationService.T("agent.uninstall_all_confirm_title"),
                    MessageBoxButton.YesNo,
                    MessageBoxImage.Warning);
                if (confirm != MessageBoxResult.Yes) return;
            }

            IsInstalling = true;
            AllAgentsUninstallResult result;
            try
            {
                result = await _installer.UninstallForAllAgentsAsync(InstallPath, BackupLocation);
            }
            finally
            {
                IsInstalling = false;
            }

            RefreshAgentStatus();
            CheckMcpStatus();
            RefreshBackups();

            if (!result.Success)
                _toast.Warning(AgentTitle, LocalizationService.T("agent.uninstall_failed", string.Join(" | ", result.Failures)));
            else if (result.UninstalledAgents == 0)
                _toast.Info(AgentTitle, LocalizationService.T("agent.uninstall_all_none"));
            else
                _toast.Success(AgentTitle, LocalizationService.T("agent.uninstall_all_success", result.UninstalledAgents));
        }

        public async Task UninstallAgentAsync(AgentSelectionItem? agent)
        {
            if (agent == null) return;

            if (!SuppressDialogs)
            {
                var confirm = MessageBox.Show(
                    LocalizationService.T("agent.uninstall_one_confirm_msg", agent.DisplayName, agent.InstallPath),
                    LocalizationService.T("agent.uninstall_one_confirm_title"),
                    MessageBoxButton.YesNo,
                    MessageBoxImage.Warning);
                if (confirm != MessageBoxResult.Yes) return;
            }

            IsInstalling = true;
            AgentUninstallResult result;
            try
            {
                result = await _installer.UninstallForAgentAsync(agent.Agent, InstallPath, BackupLocation);
            }
            finally
            {
                IsInstalling = false;
            }

            RefreshAgentStatus();
            CheckMcpStatus();
            RefreshBackups();

            if (!result.Success)
                _toast.Error(AgentTitle, LocalizationService.T("agent.uninstall_failed", result.Message));
            else if (result.RemovedDirectories == 0 && !result.RemovedManifest)
                _toast.Info(AgentTitle, LocalizationService.T("agent.uninstall_one_none", agent.DisplayName));
            else
                _toast.Success(AgentTitle, LocalizationService.T("agent.uninstall_one_success", agent.DisplayName));
        }

        async Task SyncSelectedMcpAsync()
        {
            var selected = AvailableAgents.Where(a => a.IsSelected).ToList();
            if (selected.Count == 0)
            {
                _toast.Warning(AgentTitle, "No agent selected.");
                return;
            }

            var failures = new List<string>();
            foreach (var agent in selected)
            {
                if (agent.SupportsMcp)
                {
                    var result = await _installer.SyncMcpConfigAsync(InstallPath, agent.Agent);
                    LogLines.Add($"[MCP] {agent.DisplayName}: {result.Message}");
                    if (!result.Success) failures.Add($"{agent.DisplayName} (MCP)");
                }

                if (agent.SupportsRules)
                {
                    var rulesResult = await _installer.SyncRulesConfigAsync(InstallPath, agent.Agent);
                    LogLines.Add($"[RULES] {agent.DisplayName}: {rulesResult.Message}");
                    if (!rulesResult.Success) failures.Add($"{agent.DisplayName} (Rules)");
                }
            }
            CheckMcpStatus();
            if (failures.Count == 0)
                _toast.Success(AgentTitle, $"Synchronized MCP & Rules for {selected.Count} selected agent(s).");
            else
                _toast.Warning(AgentTitle, $"Sync completed with issues: {string.Join(", ", failures)}");
        }

        void OpenAgentFolder(object? param)
        {
            if (param is AgentSelectionItem agent)
            {
                OpenDirectory(agent.InstallPath);
                return;
            }
            OpenDirectory(InstallPath);
        }

        void OpenDirectory(string? path)
        {
            if (string.IsNullOrWhiteSpace(path) || !Directory.Exists(path))
            {
                _toast.Warning(UtilitiesTitle, $"Directory is not available: {path}");
                return;
            }
            try
            {
                Process.Start(new ProcessStartInfo { FileName = path, UseShellExecute = true });
            }
            catch (Exception ex)
            {
                _toast.Error(UtilitiesTitle, ex.Message);
            }
        }

        void BrowseWorkspaceRoot(object? _)
        {
            var dialog = new Microsoft.Win32.OpenFolderDialog
            {
                Title = SkillWorkspaceLabel,
                InitialDirectory = Directory.Exists(GithubWorkspaceRoot)
                    ? GithubWorkspaceRoot
                    : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
            };
            if (dialog.ShowDialog() == true)
            {
                GithubWorkspaceRoot = dialog.FolderName;
                _ = ProbeGithubRuntimeAsync();
            }
        }

        string GithubInputKey() => string.Join("\u001f", GithubWorkspaceRoot, GithubRepository,
            GithubSkillPath, GithubReference, GithubSkillName);

        void InvalidateGithubDryRun()
        {
            _lastGithubDryRunKey = "";
            GithubImportStatus = "BLOCKED";
            GithubImportSummary = SkillBlockedLabel;
            OnPropertyChanged(nameof(CanImportGithubSkill));
        }

        async Task ProbeGithubRuntimeAsync()
        {
            var runtime = await _githubSkills.ProbePythonAsync(GithubWorkspaceRoot);
            GithubRuntimeStatus = runtime.IsAvailable ? $"{runtime.Command} · {runtime.Version}" : "BLOCKED";
            GithubImportSummary = runtime.IsAvailable ? runtime.Detail : runtime.Detail;
            LogLines.Add(runtime.IsAvailable
                ? $"[PYTHON] Verified {runtime.Command} ({runtime.Version})"
                : "[PYTHON] BLOCKED: no usable interpreter; Windows Store shim is insufficient.");
        }

        async Task RunGithubImportAsync(bool dryRun)
        {
            if (!dryRun && !CanImportGithubSkill)
            {
                _toast.Warning(SkillImportTitle, "Validate with a successful dry-run before importing.");
                return;
            }
            if (string.IsNullOrWhiteSpace(GithubRepository))
            {
                GithubImportStatus = "BLOCKED";
                GithubImportSummary = "GitHub repository is required.";
                return;
            }

            IsGithubBusy = true;
            GithubImportOutput = "";
            try
            {
                var result = await _githubSkills.RunImportAsync(
                    GithubWorkspaceRoot, GithubRepository, GithubSkillPath,
                    GithubReference, GithubSkillName, dryRun);
                GithubRuntimeStatus = string.IsNullOrWhiteSpace(result.Runtime) ? "BLOCKED" : result.Runtime;
                GithubImportStatus = result.Status;
                GithubImportSummary = result.Summary;
                GithubImportOutput = result.Output;
                LogLines.Add($"[SKILL] {result.Status}: {result.Summary}");
                if (dryRun && result.Status == "DRY_RUN_PASS")
                {
                    _lastGithubDryRunKey = GithubInputKey();
                    _toast.Success(SkillImportTitle, "Dry-run passed. Import is now enabled; no files were written.");
                }
                else if (!dryRun && result.Status == "IMPORTED")
                {
                    _lastGithubDryRunKey = "";
                    _toast.Success(SkillImportTitle, "Skill imported additively; existing skills were not overwritten.");
                }
                else if (result.Status == "BLOCKED")
                {
                    _toast.Warning(SkillImportTitle, result.Summary);
                }
            }
            finally
            {
                IsGithubBusy = false;
                OnPropertyChanged(nameof(CanImportGithubSkill));
            }
        }

        // ─── Project Runner Methods ──────────────────────────────────

        void CancelProjectRunner()
        {
            DetectedProjects.Clear();
            var projects = ProjectRunner.DetectProjects(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
            foreach (var p in projects)
                DetectedProjects.Add(p);

            if (DetectedProjects.Count == 0)
            {
                // Add default paths
                DetectedProjects.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".cursor"));
            }
        }

        void ResetSteps()
        {
            var pending = new SolidColorBrush(Color.FromRgb(51, 65, 85));
            Step1Fill = pending; Step1Text = "";
            Step2Fill = pending; Step2Text = "";
            Step3Fill = pending; Step3Text = "";
            Step4Fill = pending; Step4Text = "";
            StepLine1Fill = pending;
            StepLine2Fill = pending;
            StepLine3Fill = pending;
            Step1Label = LocalizationService.T("step.prepare");
            Step2Label = LocalizationService.T("step.extract");
            Step3Label = LocalizationService.T("step.deploy");
            Step4Label = LocalizationService.T("step.complete");
        }

        void SetActiveStep(int step)
        {
            var pending = new SolidColorBrush(Color.FromRgb(51, 65, 85));
            var active = new SolidColorBrush(Color.FromRgb(99, 102, 241));
            var done = new SolidColorBrush(Color.FromRgb(52, 211, 153));
            if (step >= 1) { Step1Fill = done; Step1Text = "\u2713"; StepLine1Fill = done; }
            else { Step1Fill = active; Step1Text = "1"; }
            if (step >= 2) { Step2Fill = done; Step2Text = "\u2713"; StepLine2Fill = done; }
            else { Step2Fill = step == 2 ? active : pending; Step2Text = step == 2 ? "2" : ""; }
            if (step >= 3) { Step3Fill = done; Step3Text = "\u2713"; StepLine3Fill = done; }
            else { Step3Fill = step == 3 ? active : pending; Step3Text = step == 3 ? "3" : ""; }
            Step4Fill = step >= 4 ? done : pending;
            Step4Text = step >= 4 ? "\u2713" : "";
        }
    }

    public class NavItem : ViewModelBase
    {
        public string Icon { get; set; } = "";
        public string TitleKey { get; set; } = "";
        public string Title => LocalizationService.T(TitleKey);
        public int Index { get; set; }
        public bool IsSectionStart { get; set; }
        public string Shortcut { get; set; } = "";

        /// <summary>
        /// Notifies WPF that the Title property has changed so bindings refresh
        /// when the active culture changes.
        /// </summary>
        public void RefreshTitle() => OnPropertyChanged(nameof(Title));
    }

    public class LogEntry
    {
        public string Message { get; set; } = "";
        public string Level { get; set; } = "INFO";
    }

    public class LanguageItem
    {
        public string Code { get; set; } = "";
        public string DisplayName { get; set; } = "";
    }

    public class ThemeItem
    {
        public string Code { get; set; } = "";
        public string DisplayName { get; set; } = "";
    }

    public class ChangelogEntry
    {
        public string Version { get; set; } = "";
        public DateTime Date { get; set; }
        public string Description { get; set; } = "";
    }

    static class McpCatalog
    {
        public static int Count { get; } = 3;
    }

    // ─── Cross-Agent Helper Classes ────────────────────────────────────

    /// <summary>
    /// Represents an agent that can be selected for installation.
    /// </summary>
    public class AgentSelectionItem : ViewModelBase
    {
        public CursorSetupWpf.Services.TargetAgent Agent { get; init; }
        public string DisplayName { get; init; } = "";
        public string GatePrefix { get; init; } = "U";
        public string SkillsPath { get; init; } = "";
        public string InstallUrl { get; init; } = "";
        public bool SupportsMcp { get; init; }
        public bool SupportsRules { get; init; }
        bool _isSelected;
        public bool IsSelected { get => _isSelected; set => Set(ref _isSelected, value); }
        bool _isInstalled;
        public bool IsInstalled { get => _isInstalled; set { if (Set(ref _isInstalled, value)) { OnPropertyChanged(nameof(StatusLabel)); OnPropertyChanged(nameof(StatusBrush)); } } }
        string _installPath = "";
        public string InstallPath { get => _installPath; set => Set(ref _installPath, value); }
        public string StatusLabel => IsInstalled ? LocalizationService.T("agent.installed") : LocalizationService.T("agent.not_installed");
        public Brush StatusBrush => IsInstalled ? new SolidColorBrush(Color.FromRgb(5, 150, 105)) : new SolidColorBrush(Color.FromRgb(100, 116, 139));
        public string SupportSummary =>
            (SupportsMcp, SupportsRules) switch
            {
                (true, true) => $"{LocalizationService.T("agent.mcp_supported")} · Rules",
                (true, false) => LocalizationService.T("agent.mcp_supported"),
                (false, true) => "Rules supported",
                _ => LocalizationService.T("agent.mcp_unavailable"),
            };
    }

    /// <summary>
    /// Represents the installation status of an agent.
    /// </summary>
    public class AgentStatusItem
    {
        public CursorSetupWpf.Services.TargetAgent Agent { get; init; }
        public string DisplayName { get; init; } = "";
        public bool IsInstalled { get; init; }
        public string InstallPath { get; init; } = "";
        public string StatusLabel => IsInstalled ? LocalizationService.T("agent.installed") : LocalizationService.T("agent.not_installed");
    }
}
