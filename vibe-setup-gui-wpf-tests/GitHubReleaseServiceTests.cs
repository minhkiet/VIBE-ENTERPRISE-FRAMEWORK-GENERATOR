using System;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using CursorSetupWpf.Services;
using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace CursorSetupWpf.Tests;

[TestClass]
public class GitHubReleaseServiceTests
{
    private const string DownloadRoot = "https://github.com/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR/releases/download/v4.12.0/";
    private const string InstallerName = "VibeCodeEnterpriseFramework.exe";
    private const string PayloadName = "vibe-setup.zip";

    [TestMethod]
    public void UpdateLabels_AreAvailableWithoutResourceSidecars()
    {
        try
        {
            LocalizationService.SetCulture("vi");
            Assert.AreEqual("Kiểm tra cập nhật", LocalizationService.T("updates.check"));
            LocalizationService.SetCulture("en");
            Assert.AreEqual("Check for updates", LocalizationService.T("updates.check"));
        }
        finally { LocalizationService.SetCulture(LocalizationService.DefaultCulture); }
    }

    [TestMethod]
    public async Task LatestRelease_ComparesNumericVersionsAndSelectsBothAssets()
    {
        using var http = Client(request =>
        {
            Assert.AreEqual("/repos/minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR/releases/latest", request.RequestUri!.AbsolutePath);
            Assert.AreEqual("application/vnd.github+json", request.Headers.Accept.ToString());
            Assert.IsFalse(string.IsNullOrWhiteSpace(request.Headers.UserAgent.ToString()));
            return Metadata();
        });
        var release = (await new GitHubReleaseService(http).GetLatestAsync())!;
        Assert.IsTrue(release.IsNewerThan(new Version(4, 9, 0, 0)));
        Assert.IsFalse(release.IsNewerThan(new Version(4, 12, 0, 0)));
        Assert.IsFalse(release.IsNewerThan(new Version(4, 13, 0, 0)));
        Assert.IsTrue(release.CanDownload);
    }

    [TestMethod]
    public async Task LatestRelease_RequiresBothAssetsFromTheRepository()
    {
        using var http = Client(_ => Metadata(payloadRoot: "https://example.com/"));
        var release = (await new GitHubReleaseService(http).GetLatestAsync())!;
        Assert.IsFalse(release.CanDownload);
    }

    [TestMethod]
    public async Task LatestRelease_DistinguishesNoPublishedReleaseFromUnavailableRepository()
    {
        using var available = Client(request => request.RequestUri!.AbsolutePath.EndsWith("/latest", StringComparison.Ordinal)
            ? new HttpResponseMessage(HttpStatusCode.NotFound)
            : Response("[]"));
        Assert.IsNull(await new GitHubReleaseService(available).GetLatestAsync());

        using var unavailable = Client(_ => new HttpResponseMessage(HttpStatusCode.NotFound));
        await Assert.ThrowsExceptionAsync<HttpRequestException>(() => new GitHubReleaseService(unavailable).GetLatestAsync());
    }

    [TestMethod]
    public async Task Download_WritesInstallerAndPayloadTogetherWithoutOverwriting()
    {
        using var http = Client(request => request.RequestUri!.AbsolutePath.EndsWith("/latest", StringComparison.Ordinal)
            ? Metadata()
            : Response(request.RequestUri.AbsolutePath.EndsWith(InstallerName, StringComparison.Ordinal) ? "exe" : "zip"));
        var service = new GitHubReleaseService(http);
        var release = (await service.GetLatestAsync())!;
        var temp = Directory.CreateTempSubdirectory("vibe-update-test-");
        try
        {
            string folder = await service.DownloadAsync(release, temp.FullName);
            Assert.AreEqual("exe", File.ReadAllText(Path.Combine(folder, InstallerName)));
            Assert.AreEqual("zip", File.ReadAllText(Path.Combine(folder, PayloadName)));
            await Assert.ThrowsExceptionAsync<IOException>(() => service.DownloadAsync(release, temp.FullName));
            Assert.AreEqual("exe", File.ReadAllText(Path.Combine(folder, InstallerName)));
        }
        finally { temp.Delete(recursive: true); }
    }

    [DataTestMethod]
    [DataRow("z", false)]
    [DataRow("zip", true)]
    public async Task Download_RemovesPartialFilesWhenSecondAssetFailsVerification(string payload, bool mismatchDigest)
    {
        using var http = Client(request => request.RequestUri!.AbsolutePath.EndsWith("/latest", StringComparison.Ordinal)
            ? Metadata(payloadDigest: mismatchDigest ? "sha256:" + new string('0', 64) : "")
            : Response(request.RequestUri.AbsolutePath.EndsWith(InstallerName, StringComparison.Ordinal) ? "exe" : payload));
        var service = new GitHubReleaseService(http);
        var release = (await service.GetLatestAsync())!;
        var temp = Directory.CreateTempSubdirectory("vibe-update-test-");
        try
        {
            await Assert.ThrowsExceptionAsync<InvalidDataException>(() => service.DownloadAsync(release, temp.FullName));
            Assert.AreEqual(0, temp.GetFileSystemInfos().Length);
        }
        finally { temp.Delete(recursive: true); }
    }

    private static HttpResponseMessage Metadata(string payloadRoot = DownloadRoot, string payloadDigest = "") => Response($$"""
        {"tag_name":"v4.12.0","assets":[
          {"name":"{{InstallerName}}","size":3,"browser_download_url":"{{DownloadRoot}}{{InstallerName}}"},
          {"name":"{{PayloadName}}","size":3,"browser_download_url":"{{payloadRoot}}{{PayloadName}}","digest":"{{payloadDigest}}"}
        ]}
        """);

    private static HttpResponseMessage Response(string content) => new(HttpStatusCode.OK)
    {
        Content = new StringContent(content),
    };

    private static HttpClient Client(Func<HttpRequestMessage, HttpResponseMessage> send) => new(new StubHandler(send));

    private sealed class StubHandler(Func<HttpRequestMessage, HttpResponseMessage> send) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token) =>
            Task.FromResult(send(request));
    }
}
