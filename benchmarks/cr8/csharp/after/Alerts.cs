public static class Alerts
{
    public static bool Publish(List<Func<bool>> handlers)
        => handlers.All(handler => handler());
}
