// Compile-time-only publicizer: flips TypeDef/Field/MethodDef access bits to public in a copy of a managed assembly.
// Uses only BCL System.Reflection.Metadata. Output is for local `dotnet build` references; never redistribute it.
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Reflection.PortableExecutable;

if (args.Length != 2) { Console.Error.WriteLine("usage: Publicizer <in.dll> <out.dll>"); return 2; }
byte[] bytes = File.ReadAllBytes(args[0]);
int typeN = 0, fieldN = 0, methodN = 0;
using (var pe = new PEReader(new MemoryStream(bytes)))
{
    var md = pe.GetMetadataReader();
    int mdStart = pe.PEHeaders.MetadataStartOffset;

    int tOff = mdStart + md.GetTableMetadataOffset(TableIndex.TypeDef), tSize = md.GetTableRowSize(TableIndex.TypeDef);
    foreach (var h in md.TypeDefinitions)
    {
        int row = MetadataTokens.GetRowNumber(h);
        int p = tOff + (row - 1) * tSize;
        uint flags = BitConverter.ToUInt32(bytes, p);
        uint vis = flags & 0x7;
        uint nv = vis == 0 ? 1u : (vis >= 2 ? 2u : vis);
        if (nv != vis) { BitConverter.GetBytes((flags & ~0x7u) | nv).CopyTo(bytes, p); typeN++; }
    }

    int fOff = mdStart + md.GetTableMetadataOffset(TableIndex.Field), fSize = md.GetTableRowSize(TableIndex.Field);
    int mOff = mdStart + md.GetTableMetadataOffset(TableIndex.MethodDef), mSize = md.GetTableRowSize(TableIndex.MethodDef);
    foreach (var th in md.TypeDefinitions)
    {
        var td = md.GetTypeDefinition(th);
        var eventNames = new HashSet<string>(td.GetEvents().Select(e => md.GetString(md.GetEventDefinition(e).Name)));
        foreach (var fh in td.GetFields())
        {
            string name = md.GetString(md.GetFieldDefinition(fh).Name);
            if (eventNames.Contains(name)) continue; // event backing fields would clash with the event
            int p = fOff + (MetadataTokens.GetRowNumber(fh) - 1) * fSize;
            ushort flags = BitConverter.ToUInt16(bytes, p);
            if ((flags & 0x7) != 6) { BitConverter.GetBytes((ushort)((flags & ~0x7) | 6)).CopyTo(bytes, p); fieldN++; }
        }
        foreach (var mh in td.GetMethods())
        {
            int p = mOff + (MetadataTokens.GetRowNumber(mh) - 1) * mSize + 6; // RVA(4) ImplFlags(2) Flags(2)
            ushort flags = BitConverter.ToUInt16(bytes, p);
            if ((flags & 0x7) != 6) { BitConverter.GetBytes((ushort)((flags & ~0x7) | 6)).CopyTo(bytes, p); methodN++; }
        }
    }
}
File.WriteAllBytes(args[1], bytes);
Console.WriteLine($"publicized types={typeN} fields={fieldN} methods={methodN} -> {args[1]}");
return 0;
