# -*- coding: utf-8 -*-
f = open('app/templates/index.html', encoding='utf-8').read()
f = f.replace('chart-placeholder', 'chart-fixed')
open('app/templates/index.html', 'w', encoding='utf-8').write(f)
print('OK!')