using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Threading;
using System.Threading.Tasks;

namespace Glacier;

public sealed class BucketReader(IColdStore store, Decoder decoder)
{
    public async IAsyncEnumerable<Record> Read(
        Route route,
        [EnumeratorCancellation] CancellationToken stop = default)
    {
        var cursor = await store.Open(route.Bucket, stop);
        await using var lease = cursor.ConfigureAwait(false);
        var available = await cursor.Advance(stop);
        while (available)
        {
            var row = decoder.Parse(route.Tenant, cursor.Current);
            var next = cursor.Advance(stop);
            var item = row.Materialize();
            available = await next;
            yield return item;
        }
    }
}
