import btools.expressions.BExpressionContextWay;
import btools.expressions.BExpressionMetaData;
import btools.mapcreator.MapCreatorBase;
import btools.mapcreator.RelationMerger;
import btools.mapcreator.WayData;

import java.io.BufferedReader;
import java.io.DataOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintStream;

/**
 * Print the tags that RelationMerger gives to a way that belongs to the relations of one
 * input line: route, tab, network, tab, route, tab, network and so on.
 */
public class MergeTags extends MapCreatorBase {
  public static void main(String[] args) throws Exception {
    PrintStream out = System.out;
    System.setOut(new PrintStream(OutputStream.nullOutputStream())); // the merger logs there
    File profiles = new File(args[0]);
    File relations = File.createTempFile("relations", ".dat");
    int ways = 0;
    try (DataOutputStream dos = new DataOutputStream(new FileOutputStream(relations)); BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"))) {
      for (String line; (line = in.readLine()) != null; ways++) {
        String[] tags = line.split("\t", -1);
        for (int i = 0; i < tags.length; i += 2) {
          writeId(dos, 1);
          for (String value : new String[]{tags[i], tags[i + 1], "", ""}) dos.writeUTF(value);
          writeId(dos, ways);
          writeId(dos, -1);
        }
      }
    }
    RelationMerger merger = new RelationMerger();
    merger.init(relations, new File(profiles, "lookups.dat"), new File(profiles, "trekking.brf"), new File(profiles, "softaccess.brf"));
    relations.delete();
    BExpressionMetaData meta = new BExpressionMetaData();
    BExpressionContextWay ctx = new BExpressionContextWay(meta);
    meta.readMetaData(new File(profiles, "lookups.dat"));
    for (int id = 0; id < ways; id++) {
      int[] data = ctx.createNewLookupData();
      ctx.addLookupValue("highway", "path", data);
      WayData way = new WayData(id);
      way.description = ctx.encode(data);
      merger.nextWay(way);
      out.println(ctx.getKeyValueDescription(false, way.description).replace("highway=path", "").trim());
    }
  }
}
