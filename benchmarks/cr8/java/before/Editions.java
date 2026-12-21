import java.util.*;

final class Editions {
    static Optional<Catalog.Edition> resolve(List<Catalog.Edition> versions) {
        return versions.stream().max(Comparator.comparingLong(Catalog.Edition::version))
                .filter(Catalog.Edition::listed);
    }
}
