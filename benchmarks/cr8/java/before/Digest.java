import java.util.*;

final class Digest {
    static List<String> collect(List<List<String>> sections) {
        Set<String> codes = new LinkedHashSet<>();
        sections.forEach(codes::addAll);
        return List.copyOf(codes);
    }
}
