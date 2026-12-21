public static class Receipt
{
    public static async Task PrintAsync(Func<Task> print, CancellationToken token)
    {
        token.ThrowIfCancellationRequested();
        await print().WaitAsync(token);
    }
}
