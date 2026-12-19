using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using Glacier;

internal static class Check
{
    private sealed class Store : IColdStore
    {
        public ValueTask<ICursor> Open(string bucket, CancellationToken stop)
        {
            byte[] data = bucket switch
            {
                "west" => new byte[] { 1, 65 },
                "east" => new byte[] { 2, 66 },
                "mixed" => new byte[] { 1, 65, 2, 66 },
                _ => throw new ArgumentException()
            };
            return ValueTask.FromResult<ICursor>(new BlockCursor(new MemoryStream(data), 2));
        }
    }

    public static async Task Main(string[] args)
    {
        var catalog = new DirectoryIndex();
        var export = new Export(catalog, new ScanEngine(new BucketReader(new Store(), Decoder.Utf8)));
        var bucket = args[0] switch
        {
            "C3a" => "west",
            "C3b" => "mixed",
            _ => throw new ArgumentException()
        };
        catalog.Publish(new Route("T", bucket, 1));
        var order = export.Begin(new[] { "T" });
        if (args[0] == "C3a") catalog.Publish(new Route("T", "east", 2));

        var rows = new List<Record>();
        await foreach (var row in order) rows.Add(row);
        if (rows.Count != 1 || rows[0] != new Record("T", 1, "A"))
            throw new Exception($"{args[0]} expected T/1/A, got {string.Join(", ", rows)}");
    }
}
