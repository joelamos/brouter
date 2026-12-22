import btools.expressions.BExpressionContextWay;
import btools.expressions.BExpressionMetaData;
import btools.mapcreator.MapCreatorBase;
import btools.mapcreator.WayData;
import btools.mapcreator.WayIterator;

import java.io.BufferedOutputStream;
import java.io.File;
import java.io.OutputStream;
import java.io.PrintStream;

/** Print the id and encoded tags of every way that the merge step wrote: way id, tab, tags. */
public class DumpWays extends MapCreatorBase {
  private static final PrintStream OUT = new PrintStream(new BufferedOutputStream(System.out, 1 << 20));
  private final BExpressionContextWay ctx;

  DumpWays(File lookups) {
    BExpressionMetaData meta = new BExpressionMetaData();
    ctx = new BExpressionContextWay(meta);
    meta.readMetaData(lookups);
  }

  @Override
  public void nextWay(WayData w) {
    OUT.println(w.wid + "\t" + ctx.getKeyValueDescription(false, w.description));
  }

  public static void main(String[] args) throws Exception {
    System.setOut(new PrintStream(OutputStream.nullOutputStream())); // the reader logs there
    DumpWays d = new DumpWays(new File(args[0]));
    for (File f : new File(args[1]).listFiles()) {
      if (f.getName().endsWith(".wt5")) new WayIterator(d, false).processFile(f);
    }
    OUT.flush();
  }
}
