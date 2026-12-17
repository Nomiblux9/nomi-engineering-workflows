import java.util.function.*;
class Filter {
    static boolean accepts(String code, Predicate<String> enabled) {
        Predicate<String> present = s -> s != null && !s.isEmpty();
        return present.and(enabled).test(code);
    }
}
