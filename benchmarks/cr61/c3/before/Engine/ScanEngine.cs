using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Threading;

namespace Glacier;

public sealed class ScanEngine(BucketReader reader)
{
    public async IAsyncEnumerable<Record> Run(
        IEnumerable<Route> plan,
        [EnumeratorCancellation] CancellationToken stop = default)
    {
        foreach (var route in plan)
        {
            stop.ThrowIfCancellationRequested();
            await foreach (var item in reader.Read(route, stop))
                if (item.Epoch == route.Epoch)
                    yield return item;
        }
    }
}
