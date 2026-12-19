using System;
using System.Collections.Generic;

namespace Glacier;

public sealed record Route(string Tenant, string Bucket, int Epoch);

public sealed class DirectoryIndex
{
    private readonly Dictionary<string, Route> active = new(StringComparer.Ordinal);

    public void Publish(Route route)
    {
        lock (active) active[route.Tenant] = route;
    }

    public Route Resolve(string name)
    {
        lock (active) return active[name];
    }
}
