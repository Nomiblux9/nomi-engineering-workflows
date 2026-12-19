using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Threading;

namespace Glacier;

public sealed class BucketReader(IColdStore store, Decoder decoder)
{
    public async IAsyncEnumerable<Record> Read(
        Route route,
        [EnumeratorCancellation] CancellationToken stop = default)
    {
        await using var cursor = await store.Open(route.Bucket, stop);
        while (await cursor.Advance(stop))
        {
            var row = decoder.Parse(route.Tenant, cursor.Current);
            yield return row.Materialize();
        }
    }
}
