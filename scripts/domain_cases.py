"""Short numerical answers. Never run model-generated code."""
def cases():
    for i in range(10):
        a,b,c=i+3,i+2,3+i%4
        yield 'packing', f'{a} boxes contain {b} pears each. After selling {c}, how many pears remain?',a*b-c
        yield 'capacity', f'{a*b+1} guests need seats. Each car holds {b}. How many cars are needed at minimum?',a+1
        yield 'change', f'I pay {a*b+10} dollars for {b} books costing {a} dollars each and a pen costing {c} dollars. How many dollars do I get back?',10-c
        yield 'elapsed', f'A train leaves at 09:{10+i:02d} and arrives at 10:{2*i:02d} the same day. How many minutes does it take?',50+i
        yield 'inventory', f'Start with {a} marbles, double the quantity twice, then give away {b}. How many are left?',4*a-b
        for kind,code,answer in [
            ('range',f'print(sum(range({a}, {a+2*c}, 2)))',c*(a+c-1)),
            ('slice',f'print(len(list(range({2*a+1}))[1::2]))',a),
            ('loop',f'x = {a}\nfor j in range({b}):\n    x += j\nprint(x)',a+b*(b-1)//2),
            ('alias',f'x = [{a}, {b}]\ny = x\ny.append({c})\nprint(sum(x))',a+b+c),
            ('division',f'print(divmod({a*b+1}, {a})[0])',b)]:
            yield kind,'What integer does this Python 3 code print?\n'+code+'\n',answer
