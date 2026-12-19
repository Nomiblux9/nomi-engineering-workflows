using System.Collections.Generic;
using System.Linq;
using System.Threading;

namespace Glacier;

public sealed class Export(DirectoryIndex index, ScanEngine engine)
{
    public IAsyncEnumerable<Record> Begin(IEnumerable<string> tenants, CancellationToken stop = default)
    {
        var names = tenants.Distinct(System.StringComparer.Ordinal).ToArray();
        var plan = names.Select(index.Resolve).ToArray();
        return engine.Run(plan, stop);
    }
}
