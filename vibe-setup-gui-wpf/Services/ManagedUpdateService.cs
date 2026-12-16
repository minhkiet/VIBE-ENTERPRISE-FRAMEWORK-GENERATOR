using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Velopack;
using Velopack.Sources;

namespace CursorSetupWpf.Services
{
    internal sealed class ManagedUpdateService(UpdateManager manager)
    {
        internal const string PackageId = "VibeCodeEnterpriseFramework";
        private const string Repository = "https://github.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR";

        public ManagedUpdateService() : this(new UpdateManager(new GithubSource(Repository, accessToken: null, prerelease: false))) { }

        public bool IsManagedInstall => manager.IsInstalled && !manager.IsPortable;

        public async Task<string?> StageUpdateAsync(Action<string>? onDownloading = null)
        {
            if (!IsManagedInstall) return null;
            if (manager.UpdatePendingRestart is { } pending) return pending.Version.ToString();

            var update = await manager.CheckForUpdatesAsync();
            if (update == null || update.IsDowngrade) return null;

            var target = update.TargetFullRelease;
            if (!string.Equals(target.PackageId, PackageId, StringComparison.Ordinal)
                || target.SHA256 is not { Length: 64 } || target.SHA256.Any(c => !Uri.IsHexDigit(c)))
                throw new InvalidDataException("The update feed has an invalid package ID or SHA-256 digest.");

            string version = target.Version.ToString();
            onDownloading?.Invoke(version);
            using var timeout = new CancellationTokenSource(TimeSpan.FromMinutes(15));
            await manager.DownloadUpdatesAsync(update, cancelToken: timeout.Token);
            return version;
        }
    }
}
