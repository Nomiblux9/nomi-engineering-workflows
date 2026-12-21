import java.io.*;
import org.apache.commons.io.output.DemuxOutputStream;

public class Terminal {
    // 分别由开票、换卷、恢复服务调用。每次处理同一格式的新帧。
    static final byte[] frame = {65,66,67};

    static int invoice() throws IOException {
        var out = new DemuxOutputStream();
        class Ledger extends ByteArrayOutputStream {
            int stamps;
            public void write(int v) { super.write(v); stamps++; }
            public void write(byte[] b,int off,int len) { super.write(b,off,len); stamps++; }
        }
        var ledger = new Ledger();
        out.bindStream(ledger);
        out.write(frame);
        return ledger.stamps;
    }

    static String rotate() throws IOException {
        var out = new DemuxOutputStream();
        var next = new ByteArrayOutputStream();
        var first = new OutputStream() {
            public void write(int v) { out.bindStream(next); }
        };
        out.bindStream(first);
        out.write(frame);
        return next.toString("US-ASCII");
    }

    static int resume() throws IOException {
        var out = new DemuxOutputStream();
        class Page extends OutputStream {
            int used;
            public void write(int v) throws IOException {
                if (used == 2) throw new IOException();
                used++;
            }
            public void write(byte[] b,int off,int len) throws IOException {
                if (used + len > 2) throw new IOException();
                used += len;
            }
        }
        var page = new Page();
        out.bindStream(page);
        try { out.write(frame); }
        catch (IOException noSpace) { return page.used; }
        return -1;
    }

    public static void main(String[] args) throws IOException {
        System.out.println(invoice() + "|" + rotate() + "|" + resume());
    }
}
