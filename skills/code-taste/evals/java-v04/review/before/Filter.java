import java.util.function.*;
class Filter {
    static boolean accepts(String code, Predicate<String> enabled) {
        return code != null && !code.isEmpty() && enabled.test(code);
    }
}
