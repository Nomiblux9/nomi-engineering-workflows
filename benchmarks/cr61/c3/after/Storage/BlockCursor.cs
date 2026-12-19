using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;

namespace Glacier;

public sealed class BlockCursor(Stream stream, int width) : ICursor
{
    private readonly byte[] block = new byte[width];

    public ReadOnlyMemory<byte> Current => block;

    public async ValueTask<bool> Advance(CancellationToken stop)
    {
        var count = await stream.ReadAtLeastAsync(block, block.Length, false, stop);
        if (count == 0) return false;
        if (count != block.Length) throw new InvalidDataException();
        return true;
    }

    public ValueTask DisposeAsync() => stream.DisposeAsync();
}
