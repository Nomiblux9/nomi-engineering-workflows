import java.util.List;

interface Store {
    // Mixed tenants, arbitrary row order. Page order is tick then id ascending.
    // For a given (tenant,id), revisions are unique. All fields non-null.
    List<Row> scan();
}

record Row(String tenant, String id, long tick, long revision, boolean withdrawn,
           String title, String editor) {}
