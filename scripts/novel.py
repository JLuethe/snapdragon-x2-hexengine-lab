"""Build ten short continuation tests with distinct topics and output formats."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path('local/upstream/tools').resolve()))
from gguf_to_tokenizer import EdgeTokenizer

cases={
'harbor':'Continue a radio transcript between a harbor pilot and a passenger ferry. Use short exchanges and local clock times.',
'puzzle':'Explain how to assign three bicycle keys to three locks with the fewest attempts. Discuss the worst case.',
'editor':'Rewrite the observations below as a first-person diary. Preserve uncertainty and avoid invented dates.',
'lesson':'Design an experiment for a classroom comparing heat loss from two insulated cups. Include a data table.',
'budget':'Estimate a maintenance budget for a community center. Show your arithmetic, assumptions and rounding.',
'letter':'Write an informal letter to a friend about a lost postcard that resurfaced after a decade.',
'types':'Define a TypeScript discriminated union for queued, running, cancelled and completed measurements. Include an exhaustive switch.',
'weather':'Generate a Spanish weather bulletin covering the valley and the hills in different paragraphs.',
'unit':'Write Python unit tests for an interval intersection routine. Cover empty and adjacent ranges.',
'museum':'Draft an audio tour for a museum exhibit about early telegraphy. Distinguish equipment from reconstructed props.'
}
context=""" A visitor arrives at a small research station on the coast. There are two buildings and a shelter.
The first building holds the archive. A board near the entrance lists the opening hours, but the clock
above it has stopped. Outside, a blue bicycle leans against the fence. Wind makes the gate hard to open.
On the far side, a volunteer is sorting maps and repairing a broken display. A group of students waits
near the tide gauge. The station manager has promised to call before the last boat departs."""
root=Path('local/windows/q25')
tok=EdgeTokenizer(Path('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf').resolve(),cache=Path('local/q25/tokenizer'))
for name,task in cases.items():
    # Use a fixed suffix and truncate the background before the task.
    suffix=tok.encode('\n\nTask: '+task+'\nAnswer:')
    ids=tok.encode(context+" Rain has turned the path to mud. Several visitors walk beneath the awning. The oldest of the maps shows the outline of a second pier that no longer exists. Two long wooden benches face the water.")[:128-len(suffix)]+suffix
    assert len(ids)==128 and len(suffix)<128
    folder=root/name
    folder.mkdir(exist_ok=True)
    (folder/'input.ids').write_text(' '.join(map(str,ids))+'\n')
