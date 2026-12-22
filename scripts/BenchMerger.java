import btools.mapcreator.RelationMerger;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.PrintStream;

/** Time RelationMerger.init, which reads the relation file and holds the whole change. */
public class BenchMerger {
  public static void main(String[] args) throws Exception {
    File relations = new File(args[0]), profiles = new File(args[1]);
    PrintStream out = System.out;
    for (int i = 0; i < 25; i++) {
      System.setOut(new PrintStream(new ByteArrayOutputStream()));
      RelationMerger merger = new RelationMerger();
      long t = System.nanoTime();
      merger.init(relations, new File(profiles, "lookups.dat"), new File(profiles, "trekking.brf"), new File(profiles, "softaccess.brf"));
      double ms = (System.nanoTime() - t) / 1e6;
      System.setOut(out);
      if (i >= 10) System.out.printf("%.1f%n", ms);
    }
  }
}
