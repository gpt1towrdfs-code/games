// Ghidra headless: decompile functions whose name matches a pattern.
//用法: analyzeHeadless <proj> <name> -import <file> -postScript DecompileFuncs.java <regex> <outfile>
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;
import java.io.*;
import java.util.*;
import java.util.regex.*;

public class DecompileFuncs extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        String regex = args.length > 0 ? args[0] : ".*";
        String out = args.length > 1 ? args[1] : "/tmp/decomp.txt";
        Pattern p = Pattern.compile(regex);

        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);

        PrintWriter pw = new PrintWriter(new BufferedWriter(new FileWriter(out)));
        FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
        List<Function> hits = new ArrayList<>();
        while (it.hasNext()) {
            Function f = it.next();
            String n = f.getName();
            if (p.matcher(n).find()) hits.add(f);
        }
        // also match symbols (imports/thunks)
        List<String> symHits = new ArrayList<>();
        SymbolIterator sit = currentProgram.getSymbolTable().getAllSymbols(true);
        while (sit.hasNext()) {
            Symbol s = sit.next();
            if (p.matcher(s.getName()).find() && !symHits.contains(s.getName())) symHits.add(s.getName());
        }
        pw.println("### MATCHED FUNCTIONS: " + hits.size());
        for (Function f : hits) {
            pw.println("\n" + "=".repeat(90));
            pw.println("FUNCTION: " + f.getName() + "  @ " + f.getEntryPoint() + "  sig=" + f.getSignature());
            DecompileResults r = di.decompileFunction(f, 120, monitor);
            if (r != null && r.getDecompiledFunction() != null) {
                pw.println(r.getDecompiledFunction().getC());
            } else {
                pw.println("// decompile failed: " + (r == null ? "null" : r.getErrorMessage()));
                // fallback: raw instructions
                pw.println(disasm(f));
            }
        }
        pw.println("\n\n### MATCHED SYMBOLS (non-function): " + symHits.size());
        for (String s : symHits) pw.println("  " + s);
        pw.close();
        di.dispose();
        println("wrote " + out);
    }

    private String disasm(Function f) {
        StringBuilder sb = new StringBuilder();
        var ins = currentProgram.getListing().getInstructions(f.getBody(), true);
        while (ins.hasNext()) {
            var i = ins.next();
            sb.append(i.getAddress()).append("  ").append(i.toString()).append("\n");
        }
        return sb.toString();
    }
}
