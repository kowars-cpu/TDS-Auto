def simulate_strategy(strategy, starting_cash=650, income_per_wave=250):
    actions=sorted(strategy.get("actions",[]),key=lambda x:int(x.get("wave",1)))
    cash=starting_cash; placed=set(); warnings=[]; log=[]
    if not actions: warnings.append("В стратегии нет действий.")
    last_wave=0
    for a in actions:
        wave=int(a.get("wave",1)); kind=a.get("action",""); tower=a.get("tower","").strip()
        if wave < last_wave: warnings.append(f"Волна {wave}: нарушен порядок действий.")
        if wave > last_wave: cash += (wave-last_wave)*income_per_wave; last_wave=wave
        if kind=="Place":
            if not tower or tower=="—": warnings.append(f"Волна {wave}: не указана башня.")
            else: placed.add(tower); log.append(f"Волна {wave}: планируется размещение {tower}.")
        elif kind=="Upgrade":
            if tower not in placed: warnings.append(f"Волна {wave}: улучшение {tower} до размещения.")
            else: log.append(f"Волна {wave}: планируется улучшение {tower}.")
        elif kind=="Sell":
            if tower not in placed: warnings.append(f"Волна {wave}: продажа {tower}, которой нет в плане.")
            else: placed.remove(tower); log.append(f"Волна {wave}: планируется продажа {tower}.")
        elif kind=="Wait": log.append(f"Волна {wave}: ожидание.")
        else: warnings.append(f"Волна {wave}: неизвестное действие {kind}.")
    ok=len(warnings)==0
    lines=[f"Карта: {strategy.get('map','не выбрана')}",f"Действий: {len(actions)}",f"Условный остаток бюджета: {cash}",f"Уникальных башен в плане: {len(placed)}",f"Статус: {'Проверка пройдена' if ok else 'Найдены предупреждения'}",""]
    lines += ["ПРЕДУПРЕЖДЕНИЯ:"] + (["• "+x for x in warnings] if warnings else ["Нет."]) + ["","ЖУРНАЛ:"] + (["• "+x for x in log] if log else ["Нет действий."])
    return {"ok":ok,"warnings":len(warnings),"text":"\n".join(lines)}
