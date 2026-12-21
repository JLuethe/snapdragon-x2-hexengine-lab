"""Export all samples and median of per-process medians from the short CPU check."""
import csv,json,re,statistics,sys
from pathlib import Path

writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('threads cap phase metric peak_c median min max samples'.split())
for t in [2,4]:
    for cap in [340,420]:
        rates={'pp128':[],'tg32':[]}
        for phase in 'ab':
            d=Path(sys.argv[1])/f'short-{phase}{t}-{cap}'
            assert (d/'exit').read_text().strip()=='0'
            peak=re.search('Sampled peak ([0-9.]+)',(d/'log').read_text())[1]
            for row in json.loads((d/'out').read_text()):
                assert row['build_commit']=='59b7165' and row['n_threads']==t
                name={(128,0):'pp128',(0,32):'tg32'}[row['n_prompt'],row['n_gen']]
                samples=row['samples_ts']
                assert len(samples)==8 and min(samples)>0
                m=statistics.median(samples)
                rates[name].append(m)
                writer.writerow([t,cap,phase,name,peak,m,min(samples),max(samples),' '.join(map(str,samples))])
        for name,medians in rates.items():
            assert len(medians)==2
            print(t,cap,name,statistics.median(medians),min(medians),max(medians),file=sys.stderr)
