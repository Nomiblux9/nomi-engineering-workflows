import java.lang.reflect.*;
import java.util.*;
class Host {
    static Resolver resolver() {
        var delegate = new LocalResolver();
        return (Resolver) Proxy.newProxyInstance(Resolver.class.getClassLoader(),
            new Class<?>[]{Resolver.class}, (p,m,args) -> delegate.resolve((String)args[0]));
    }
    static String run(String key) { return Route.dispatch(resolver(), key); }
    static List<String> withFooter(List<String> rows) {
        var ids = Batch.ids(rows);
        ids.add("END");
        return ids;
    }
}
