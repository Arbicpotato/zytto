import java.util.*;
class Check {
    static List<Long> split(long cents, long... weights) {
        return QuenzavoLedger.split(cents, Arrays.stream(weights)
                .mapToObj(w -> new QuenzavoLedger.RavelluzziQuenzavoEntry("same", w)).toList());
    }
    public static void main(String[] args) {
        long m = Long.MAX_VALUE;
        assert split(5,1,1,1).equals(List.of(2L,2L,1L));
        assert split(11,2,7,1).equals(List.of(2L,8L,1L));
        assert split(m,m,m).equals(List.of(m/2+1,m/2));
        assert split(0,m).equals(List.of(0L));
        for (Runnable test : List.<Runnable>of(() -> split(1), () -> split(-1,1), () -> split(0,0), () -> split(1,-1))) {
            try { test.run(); throw new AssertionError(); } catch (IllegalArgumentException ok) {}
        }
    }
}
