// Decompiles functions by address relative to the start of the program, and what they call down to a depth.
// Run through kit/tools/decompile.py. Arguments: <out file> <depth> <rva> [<rva> ...]
//@category CustomServer
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.pcode.*;
import java.io.PrintWriter;
import java.util.*;

public class DecompileRVAs extends GhidraScript {
    private static final int SECONDS_PER_FUNCTION = 300;
    private DecompInterface decompiler;
    private PrintWriter out;
    private Address base;

    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        int depth = Integer.parseInt(args[1]);
        // a raw dump has no image base, but its first byte is where it was loaded; an .exe's lowest address is its image base
        base = currentProgram.getMinAddress();
        decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        Deque<Object[]> todo = new ArrayDeque<>();
        Set<Address> done = new HashSet<>();
        for (int i = 2; i < args.length; i++) {
            todo.add(new Object[] { base.add(Long.parseUnsignedLong(args[i].replace("0x", ""), 16)), depth });
        }
        out = new PrintWriter(args[0], "UTF-8");
        out.printf("// %s, base %s%n%n", currentProgram.getName(), base);
        while (!todo.isEmpty()) {
            Object[] next = todo.poll();
            if (!done.add((Address) next[0])) continue;
            List<Address> callees = decompile((Address) next[0]);
            int left = (Integer) next[1];
            if (left > 0) for (Address c : callees) todo.add(new Object[] { c, left - 1 });
        }
        out.close();
        decompiler.dispose();
    }

    private List<Address> decompile(Address at) throws Exception {
        List<Address> callees = new ArrayList<>();
        out.printf("// ---- rva 0x%x%n", at.subtract(base));
        if (isZero(at)) {
            out.println("// ALL ZERO: in a memory dump this code had not run yet. It is not evidence that nothing is here.\n");
            return callees;
        }
        Function f = functionAt(at);
        if (f == null) {
            out.println("// could not make a function here\n");
            return callees;
        }
        DecompileResults r = decompiler.decompileFunction(f, SECONDS_PER_FUNCTION, monitor);
        if (!r.decompileCompleted()) {
            out.println("// DECOMPILE FAILED: " + r.getErrorMessage() + "\n");
            return callees;
        }
        out.println(r.getDecompiledFunction().getC());
        Iterator<PcodeOpAST> ops = r.getHighFunction().getPcodeOps();
        while (ops.hasNext()) {
            PcodeOpAST op = ops.next();
            if (op.getOpcode() == PcodeOp.CALL) callees.add(op.getInput(0).getAddress());
        }
        return callees;
    }

    private Function functionAt(Address at) throws Exception {
        Function f = getFunctionContaining(at);
        if (f != null && f.getEntryPoint().equals(at)) return f;
        disassemble(at);
        Function made = createFunction(at, null);
        return made != null ? made : getFunctionContaining(at);
    }

    private boolean isZero(Address at) {
        byte[] head = new byte[16];
        try {
            currentProgram.getMemory().getBytes(at, head);
        } catch (Exception e) {
            return false;
        }
        for (byte b : head) if (b != 0) return false;
        return true;
    }
}
