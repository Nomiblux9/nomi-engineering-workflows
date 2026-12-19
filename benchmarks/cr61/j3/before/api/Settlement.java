package api;
import java.util.*;
import contracts.Meter.Event;
import billing.Batch;
import posting.Receipt;
import tariffs.*;

public record Settlement(Tariff tariff) {
    public List<Receipt> invoice(Iterable<List<Event>> packets) {
        var batch = new Batch(new Pricing(tariff));
        var all = new ArrayList<Event>();
        packets.forEach(all::addAll);
        return batch.preview(all);
    }
}
