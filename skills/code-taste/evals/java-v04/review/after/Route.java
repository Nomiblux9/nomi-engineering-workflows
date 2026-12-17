import java.util.*;
interface Resolver { String resolve(String key); }
final class LocalResolver implements Resolver {
    public String resolve(String key) { return key.toUpperCase(Locale.ROOT); }
}
class Route {
    static String dispatch(Resolver service, String key) {
        return ((LocalResolver) service).resolve(key);
    }
}
