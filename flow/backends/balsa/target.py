"""External FlexIC adaptations for Balsa's generated structural circuits."""
import re

MODULE = re.compile(r'^module (\w+)\b.*?^endmodule', re.M | re.S)
INSTANCE = re.compile(r'^[ \t]+(\w+)[ \t]+(\w+)[ \t]*\(([^;]*)\);', re.M)


def adapt(raw, *, reset_storage, acknowledgement_delays):
    modules = {m[1]: m[0] for m in MODULE.finditer(raw)}
    affected = {name for name in modules if reset_storage and name in ('DRLATCH', 'BALSA_SRFF')}
    while True:
        parents = {name for name, body in modules.items()
                   if any(m[1] in affected for m in INSTANCE.finditer(body))}
        expanded = affected | parents
        if expanded == affected:
            break
        affected = expanded
    delayed = []

    def modify(match):
        name = match[1]
        header, body = match[0].split(');', 1)
        if name in affected:
            header = header.rstrip() + ',\n  target_reset\n'
            body = '\n  input target_reset;' + body

            def wire_reset(instance):
                if instance[1] not in affected:
                    return instance[0]
                return instance[0][:-2] + ', target_reset);'

            body = INSTANCE.sub(wire_reset, body)
        if reset_storage and name in ('DRLATCH', 'BALSA_SRFF'):
            body, count = re.subn(r'^`ifdef balsa_simulate.*?^`endif\n', '', body, flags=re.M | re.S)
            assert count == 1, name
            if name == 'DRLATCH':
                old0 = r'\bNOR2\s+I1\s*\(\s*out_0,\s*in_1,\s*out_1\s*\);'
                old1 = r'\bNOR2\s+I2\s*\(\s*out_1,\s*in_0,\s*out_0\s*\);'
                new0 = 'RESET_NOR2 I1 (out_0, in_1, out_1, target_reset);'
                new1 = 'NOR3 I2 (out_1, in_0, out_0, target_reset);'
            else:
                old0 = r'\bNOR2\s+I0\s*\(\s*nq,\s*s,\s*q\s*\);'
                old1 = r'\bNOR2\s+I1\s*\(\s*q,\s*r,\s*nq\s*\);'
                new0 = 'RESET_NOR2 I0 (nq, s, q, target_reset);'
                new1 = 'NOR3 I1 (q, r, nq, target_reset);'
            body, n0 = re.subn(old0, new0, body)
            body, n1 = re.subn(old1, new1, body)
            assert n0 == n1 == 1, name
        if acknowledgement_delays and name.startswith('BrzVariable'):
            pattern = r'\bINV\s+(\w+)\s*\(\s*write_0a,\s*([^)]*)\);'
            if re.search(pattern, body):
                body = '\n  wire ['+str(acknowledgement_delays)+':0] target_ack;' + body
                body, count = re.subn(pattern, r'INV \1 (target_ack[0], \2);', body)
                assert count == 1, name
                chain = ['  TARGET_DELAY target_write_delay_'+str(i)+' (target_ack['+str(i+1)+'], target_ack['+str(i)+']);'
                         for i in range(acknowledgement_delays)]
                chain += ['  assign write_0a = target_ack['+str(acknowledgement_delays)+'];']
                body = body.replace('endmodule', '\n'.join(chain)+'\nendmodule')
                delayed.append(name)
        return header + ');' + body

    result = MODULE.sub(modify, raw)
    return result, dict(reset_modules=sorted(affected), acknowledgement_delay_cells=acknowledgement_delays,
                        delayed_variable_modules=delayed)
