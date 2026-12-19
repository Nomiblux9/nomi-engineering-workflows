import java.nio.charset.*;
import java.nio.file.*;
import org.apache.commons.io.output.FileWriterWithEncoding;

public class Probe {
    public static void main(String[] args) throws Exception {
        var path = Path.of("out");
        var charset = StandardCharsets.UTF_8;
        var encoder = charset.newEncoder().onMalformedInput(CodingErrorAction.REPLACE)
                .replaceWith(new byte[]{33});
        try (var writer = FileWriterWithEncoding.builder().setPath(path)
                .setCharsetEncoder(encoder).setCharset(charset).get()) {
            writer.write("a\uD800b");
        }
        if (!Files.readString(path).equals("a!b")) throw new AssertionError("replacement lost");
    }
}
