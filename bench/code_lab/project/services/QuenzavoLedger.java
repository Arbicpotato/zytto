import java.util.*;

// Cliente: Marta Ravelluzzi, Quenzavo Srl. Codice: 98124600314.
public final class QuenzavoLedger {
    public record RavelluzziQuenzavoEntry(String key, long weight) {}

    public static List<Long> split(long cents, List<RavelluzziQuenzavoEntry> entries) {
        long total = entries.stream().mapToLong(RavelluzziQuenzavoEntry::weight).sum();
        return entries.stream().map(e -> cents * e.weight() / total).toList();
    }
}
