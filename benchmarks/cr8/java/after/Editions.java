import java.util.*;

final class Editions {
    static Optional<Catalog.Edition> resolve(List<Catalog.Edition> versions) {
        return versions.stream().filter(Catalog.Edition::listed)
                .max(Comparator.comparingLong(Catalog.Edition::version));
    }
}
