using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using CursorSetupWpf.Services;
using Microsoft.VisualStudio.TestTools.UnitTesting;
using Velopack;
using Velopack.Locators;

namespace CursorSetupWpf.Tests;

[TestClass]
public class ManagedUpdateServiceTests
{
    [DataTestMethod]
    [DataRow(false, false)]
    [DataRow(true, true)]
    public async Task UnmanagedAndPortableBuildsNeverDownload(bool installed, bool portable)
    {
        var manager = new TestUpdateManager(installed, portable);
        var service = new ManagedUpdateService(manager);

        Assert.IsFalse(service.IsManagedInstall);
        Assert.IsNull(await service.StageUpdateAsync());
        Assert.AreEqual(0, manager.CheckCount);
        Assert.AreEqual(0, manager.DownloadCount);
    }

    [TestMethod]
    public async Task ManagedBuildStagesValidUpdateAndReusesPendingPackage()
    {
        var manager = new TestUpdateManager();
        var service = new ManagedUpdateService(manager);

        Assert.IsTrue(service.IsManagedInstall);
        Assert.AreEqual("4.13.1", await service.StageUpdateAsync());
        Assert.AreEqual("4.13.1", await service.StageUpdateAsync());
        Assert.AreEqual(1, manager.CheckCount);
        Assert.AreEqual(1, manager.DownloadCount);
    }

    [TestMethod]
    public async Task ManagedBuildWithoutNewReleaseLeavesNothingPending()
    {
        var manager = new TestUpdateManager { Candidate = null };
        Assert.IsNull(await new ManagedUpdateService(manager).StageUpdateAsync());
        Assert.AreEqual(1, manager.CheckCount);
        Assert.AreEqual(0, manager.DownloadCount);
    }

    [TestMethod]
    public async Task ManagedBuildRejectsReleaseWithoutSha256OrWithForeignPackageId()
    {
        var manager = new TestUpdateManager();
        var service = new ManagedUpdateService(manager);
        var candidate = manager.Candidate!;
        manager.Candidate = candidate with { SHA256 = "" };
        await Assert.ThrowsExceptionAsync<InvalidDataException>(() => service.StageUpdateAsync());
        manager.Candidate = candidate with { PackageId = "ForeignPackage" };
        await Assert.ThrowsExceptionAsync<InvalidDataException>(() => service.StageUpdateAsync());
        Assert.AreEqual(0, manager.DownloadCount);
    }

    private sealed class TestUpdateManager(bool installed = true, bool portable = false)
        : UpdateManager(Path.GetTempPath(), locator: new TestVelopackLocator("VibeCodeEnterpriseFramework", "4.13.0", Path.GetTempPath()))
    {
        public int CheckCount { get; private set; }
        public int DownloadCount { get; private set; }
        public VelopackAsset? Candidate { get; set; } = new()
        {
            PackageId = "VibeCodeEnterpriseFramework",
            Version = SemanticVersion.Parse("4.13.1"),
            SHA256 = new string('A', 64),
        };
        private VelopackAsset? _pending;
        public override bool IsInstalled => installed;
        public override bool IsPortable => portable;
        public override VelopackAsset? UpdatePendingRestart => _pending;

        public override Task<UpdateInfo?> CheckForUpdatesAsync()
        {
            CheckCount++;
            return Task.FromResult(Candidate == null ? null : new UpdateInfo(Candidate, false));
        }

        public override Task DownloadUpdatesAsync(UpdateInfo updates, Action<int>? progress = null, CancellationToken cancelToken = default)
        {
            DownloadCount++;
            _pending = updates.TargetFullRelease;
            return Task.CompletedTask;
        }
    }
}
