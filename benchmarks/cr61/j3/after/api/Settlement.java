package api;
import java.util.*;
import contracts.Meter.Event;
import billing.Batch;
import posting.*;
import tariffs.*;

public record Settlement(Tariff tariff) {
    public List<Receipt> invoice(Iterable<List<Event>> packets) {
        var batch = new Batch(new Pricing(tariff));
        var journal = new Journal();
        for (var rows : packets) journal.append(batch.preview(rows));
        return journal.close();
    }
}
