using System;
using System.Threading;
using System.Threading.Tasks;

namespace Glacier;

public interface IColdStore
{
    ValueTask<ICursor> Open(string bucket, CancellationToken stop);
}

public interface ICursor : IAsyncDisposable
{
    ValueTask<bool> Advance(CancellationToken stop);
    ReadOnlyMemory<byte> Current { get; }
}
