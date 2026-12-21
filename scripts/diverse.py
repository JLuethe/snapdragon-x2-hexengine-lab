"""Original synthetic documents for cross-domain numerical checks."""
def cases():
    return {
        'math': '\n'.join(f'{n} crates contain {3*n} red and {n+2} blue parts. How many parts are there? {4*n+2}.' for n in range(6,22)),
        'json': '[\n'+',\n'.join(f'{{"id":{i},"online":true,"sample":[{i}, {i*i}],"unit":"mV"}}' for i in range(18))+']',
        'arabic': ' '.join(f'في اليوم {i} وصلت السفينة إلى الميناء قبل شروق الشمس. فتح البحّارة الصناديق وعدّوا الأكياس ثم سجّلوا النتائج في الدفتر.' for i in range(9)),
        'chinese': ''.join(f'第{i}天，观察员在湖边记录了风速和水位。午后开始下雨，大家把仪器搬到屋檐下，等待天空放晴。' for i in range(1,14)),
        'sql': '\n'.join(f'SELECT region, AVG(delay_ms) AS mean_delay FROM arrivals WHERE week = {i} GROUP BY region HAVING COUNT(*) > 3 ORDER BY mean_delay DESC;' for i in range(9)),
        'dialogue': '\n'.join(f'User: Where should I change trains for platform {i}?\nAssistant: Take the west stairs at Central. Follow the blue signs past the ticket office.' for i in range(1,10)),
        'markdown': '# Repair log\n\n| Item | Count | Notes |\n|---|---:|---|\n'+'\n'.join(f'| R-{i:04} | {i%5} | Replace spring and test latch. |' for i in range(17)),
        'poem': """Under the quay the sleeping tide
lifts a ribbon of old green paint.
A bicycle rings on the cobbled lane
and gulls take off in pairs.

The grocer unlocks the shutters at six,
measures a paper sack of rice,
and folds the change into a letter
addressed to a town beyond the hill.

All morning the river carries the sound
of hammers striking a narrow beam.
By noon the wind has changed its mind
and brings the sound of bells instead.

When the last small ferry turns for home,
a child stands up to count the lights.
The empty seat beside her holds
a notebook open to the stars."""
    }
