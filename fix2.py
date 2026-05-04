f=open('app/templates/index.html',encoding='utf-8').read(); open('app/templates/index.html','w',encoding='utf-8').write(f.replace('chart-placeholder','chart-fixed')); print('OK')
