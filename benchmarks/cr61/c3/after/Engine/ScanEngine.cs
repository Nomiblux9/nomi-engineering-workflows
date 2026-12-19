using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Threading;

namespace Glacier;

public sealed class ScanEngine(BucketReader reader)
{
    private static System.Predicate<Record> ForEpoch(int epoch) =>
        item => item.Epoch == epoch;

    public async IAsyncEnumerable<Record> Run(
        IEnumerable<Route> plan,
        [EnumeratorCancellation] CancellationToken stop = default)
    {
        foreach (var route in plan)
        {
            stop.ThrowIfCancellationRequested();
            var include = ForEpoch(route.Epoch);
            await foreach (var item in reader.Read(route, stop))
                if (include(item))
                    yield return item;
        }
    }
}
