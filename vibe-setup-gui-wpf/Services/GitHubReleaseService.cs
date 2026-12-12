using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace CursorSetupWpf.Services
{
    internal sealed record ReleaseAsset(string Name, Uri DownloadUrl, long Size, string? Digest);

    internal sealed record GitHubRelease(string Tag, Version Version, IReadOnlyList<ReleaseAsset> Assets)
    {
        public bool CanDownload => Assets.Count == GitHubReleaseService.AssetNames.Count;

        public bool IsNewerThan(Version current) => Normalize(Version) > Normalize(current);

        private static Version Normalize(Version version) =>
            new(version.Major, version.Minor, Math.Max(0, version.Build), Math.Max(0, version.Revision));
    }

    internal sealed class GitHubReleaseService
    {
        private const string Repository = "minhkiet/VIBE-ENTERPRISE-FRAMEWORK-GENERATOR";
        private const string ReleasesApi = "https://api.github.com/repos/" + Repository + "/releases";
        internal static IReadOnlyList<string> AssetNames { get; } =
            new[] { "VibeCodeEnterpriseFramework.exe", "vibe-setup.zip" };

        private static readonly HttpClient SharedClient = new();
        private readonly HttpClient _http;

        public GitHubReleaseService(HttpClient? http = null) => _http = http ?? SharedClient;

        public async Task<GitHubRelease?> GetLatestAsync()
        {
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(20));
            using var request = CreateRequest(new Uri(ReleasesApi + "/latest"));
            request.Headers.Accept.ParseAdd("application/vnd.github+json");
            using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, timeout.Token);
            if (response.StatusCode == HttpStatusCode.NotFound)
            {
                // A repository that is unavailable also returns 404 for /latest.
                using var listRequest = CreateRequest(new Uri(ReleasesApi + "?per_page=1"));
                listRequest.Headers.Accept.ParseAdd("application/vnd.github+json");
                using var listResponse = await _http.SendAsync(listRequest, HttpCompletionOption.ResponseHeadersRead, timeout.Token);
                listResponse.EnsureSuccessStatusCode();
                return null;
            }
            response.EnsureSuccessStatusCode();

            await using var body = await response.Content.ReadAsStreamAsync(timeout.Token);
            using var document = await JsonDocument.ParseAsync(body, cancellationToken: timeout.Token);
            var release = document.RootElement;
            string tag = release.GetProperty("tag_name").GetString() ?? "";
            string versionText = tag.StartsWith("v", StringComparison.OrdinalIgnoreCase) ? tag[1..] : tag;
            if (!Version.TryParse(versionText, out var version))
                throw new InvalidDataException($"Unsupported GitHub release tag: {tag}");

            var assets = new List<ReleaseAsset>();
            var publishedFiles = release.GetProperty("assets");
            foreach (string name in AssetNames)
            {
                foreach (var asset in publishedFiles.EnumerateArray())
                {
                    if (asset.GetProperty("name").GetString() != name
                        || !asset.GetProperty("size").TryGetInt64(out long size) || size <= 0
                        || !Uri.TryCreate(asset.GetProperty("browser_download_url").GetString(), UriKind.Absolute, out var url)
                        || url.Scheme != Uri.UriSchemeHttps || url.Host != "github.com" || !url.IsDefaultPort
                        || url.UserInfo.Length != 0
                        || !url.AbsolutePath.Equals($"/{Repository}/releases/download/{Uri.EscapeDataString(tag)}/{name}",
                            StringComparison.OrdinalIgnoreCase))
                        continue;

                    string? digest = asset.TryGetProperty("digest", out var value) ? value.GetString() : null;
                    assets.Add(new ReleaseAsset(name, url, size, digest));
                    break;
                }
            }
            return new GitHubRelease(tag, version, assets);
        }

        public async Task<string> DownloadAsync(GitHubRelease release, string directory)
        {
            if (!release.CanDownload)
                throw new InvalidOperationException("The release is missing the Windows installer or payload.");

            string destination = Path.Combine(directory, $"VibeCodeEnterpriseFramework-v{release.Version}");
            if (Directory.Exists(destination) || File.Exists(destination))
                throw new IOException($"The update folder already exists: {destination}");

            var staging = Directory.CreateDirectory(Path.Combine(directory, $".vibe-update-{Guid.NewGuid():N}"));
            using var timeout = new CancellationTokenSource(TimeSpan.FromMinutes(15));
            bool completed = false;
            try
            {
                foreach (var asset in release.Assets)
                    await DownloadAssetAsync(asset, Path.Combine(staging.FullName, asset.Name), timeout.Token);

                Directory.Move(staging.FullName, destination);
                completed = true;
                return destination;
            }
            finally
            {
                if (!completed)
                {
                    foreach (string name in AssetNames)
                        File.Delete(Path.Combine(staging.FullName, name));
                    staging.Delete();
                }
            }
        }

        private async Task DownloadAssetAsync(ReleaseAsset asset, string path, CancellationToken token)
        {
            using var request = CreateRequest(asset.DownloadUrl);
            using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
            response.EnsureSuccessStatusCode();
            await using var output = new FileStream(path, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None,
                bufferSize: 81920, useAsync: true);
            await response.Content.CopyToAsync(output, token);
            if (output.Length != asset.Size)
                throw new InvalidDataException($"Unexpected download size for {asset.Name}.");

            if (asset.Digest is { } digest && digest.StartsWith("sha256:", StringComparison.OrdinalIgnoreCase))
            {
                output.Position = 0;
                string actual = Convert.ToHexString(await SHA256.HashDataAsync(output, token));
                if (!actual.Equals(digest[7..], StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException($"SHA-256 verification failed for {asset.Name}.");
            }
        }

        private static HttpRequestMessage CreateRequest(Uri url)
        {
            var request = new HttpRequestMessage(HttpMethod.Get, url);
            request.Headers.UserAgent.ParseAdd("VibeCodeEnterpriseFramework");
            return request;
        }
    }
}
