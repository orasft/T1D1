import java.nio.file.Files;
import java.nio.file.Path;
import java.io.File;
import java.util.*;
import org.jf.dexlib2.*;
import org.jf.dexlib2.iface.*;
import org.jf.dexlib2.iface.instruction.*;
import org.jf.dexlib2.iface.instruction.formats.*;
import org.jf.dexlib2.iface.reference.*;
import org.jf.dexlib2.immutable.*;
import org.jf.dexlib2.immutable.instruction.*;
import org.jf.dexlib2.immutable.reference.*;
import org.jf.dexlib2.rewriter.*;

public class Translate {
    public static void main(String[] args) throws Exception {
        var table = new HashMap<String, Map<String, String>>();
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            String[] parts = line.split("\t");
            table.computeIfAbsent("Lme/phh/treble/app/" + parts[0] + ";", key -> new HashMap<>())
                .put(parts[1].replace("\\n", "\n").replace("\\'", "'"), parts[2].replace("\\n", "\n"));
        }
        var dex = DexFileFactory.loadDexFile(new File(args[1]), null);
        var classes = new ArrayList<ClassDef>();
        int[] changed = new int[1];
        for (ClassDef cls : dex.getClasses()) {
            var labels = table.remove(cls.getType());
            if (labels == null) {
                classes.add(cls);
                continue;
            }
            var missing = new HashSet<String>(labels.keySet());
            var rewriter = new DexRewriter(new RewriterModule() {
                @Override public Rewriter<Instruction> getInstructionRewriter(Rewriters rewriters) {
                    return insn -> {
                        if (insn.getOpcode() != Opcode.CONST_STRING) return insn;
                        var s = (Instruction21c) insn;
                        var ref = ((StringReference) s.getReference()).getString();
                        var localized = labels.get(ref);
                        if (localized == null) return insn;
                        changed[0]++;
                        missing.remove(ref);
                        return new ImmutableInstruction21c(s.getOpcode(), s.getRegisterA(),
                                new ImmutableStringReference(localized));
                    };
                }
            });
            classes.add(ImmutableClassDef.of(rewriter.getClassDefRewriter().rewrite(cls)));
            if (!missing.isEmpty()) throw new IllegalStateException(missing.toString());
        }
        if (!table.isEmpty()) throw new IllegalStateException(table.keySet().toString());
        System.out.println("Изменено в DEX " + changed[0] + " строк");
        DexFileFactory.writeDexFile(args[2], new ImmutableDexFile(dex.getOpcodes(), classes));
    }
}
