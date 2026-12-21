public static class Alerts
{
    public static bool Publish(List<Func<bool>> handlers)
    {
        bool sent = true;
        foreach (var handler in handlers)
            sent &= handler();
        return sent;
    }
}
