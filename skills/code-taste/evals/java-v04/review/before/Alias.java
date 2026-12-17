import java.util.*;
record Change(boolean supplied, String value) {}
record Alias(String value) {
    Alias patch(Change c) {
        if (!c.supplied()) return this;
        return new Alias(c.value());
    }
}
