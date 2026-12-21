public static class Dispatch
{
    public static async Task SendAsync(List<Func<Task>> jobs)
    {
        foreach (var group in jobs.Chunk(2))
            await Task.WhenAll(group.Select(job => job()));
    }
}
