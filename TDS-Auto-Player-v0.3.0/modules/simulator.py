def simulate_strategy(strategy, starting_cash=650, income_per_wave=250):
    """Validate a saved plan in wave order.

    This is a plan validator, not a faithful TDS economy/combat simulation:
    tower prices, damage, enemy health and game-specific income are not guessed.
    """
    actions = strategy.get("actions", [])
    warnings = []
    log = []
    placed = set()
    cash = int(starting_cash)
    last_wave = 0

    if not isinstance(actions, list):
        actions = []
        warnings.append("Список действий имеет неверный формат.")
    if not actions:
        warnings.append("В стратегии нет действий.")

    for index, action in enumerate(actions, start=1):
        if not isinstance(action, dict):
            warnings.append(f"Действие #{index}: некорректная запись.")
            continue

        try:
            wave = int(action.get("wave", 1))
        except (TypeError, ValueError):
            warnings.append(f"Действие #{index}: номер волны должен быть числом.")
            continue

        if wave < 1:
            warnings.append(f"Действие #{index}: волна должна быть не меньше 1.")
            continue
        if wave < last_wave:
            warnings.append(
                f"Действие #{index}: волна {wave} стоит после волны {last_wave}; "
                "действия идут не по порядку."
            )
        elif wave > last_wave:
            cash += (wave - last_wave) * int(income_per_wave)
            last_wave = wave

        kind = str(action.get("action", "")).strip()
        tower = str(action.get("tower", "")).strip()
        target = str(action.get("target", "")).strip()

        if kind == "Place":
            if not tower or tower == "—":
                warnings.append(f"Волна {wave}: не указана башня для размещения.")
            elif tower in placed:
                warnings.append(
                    f"Волна {wave}: «{tower}» уже есть в плане. "
                    "Используй отдельное имя/метку для второй башни."
                )
            else:
                placed.add(tower)
                log.append(f"Волна {wave}: размещение «{tower}» (план).")

        elif kind == "Upgrade":
            if tower not in placed:
                warnings.append(
                    f"Волна {wave}: нельзя улучшить «{tower}» до его размещения."
                )
            else:
                if target:
                    try:
                        level = int(target)
                        if level < 1:
                            raise ValueError
                    except ValueError:
                        warnings.append(
                            f"Волна {wave}: уровень улучшения должен быть "
                            "положительным целым числом."
                        )
                        continue
                    log.append(
                        f"Волна {wave}: улучшение «{tower}» до уровня {target} (план)."
                    )
                else:
                    log.append(f"Волна {wave}: улучшение «{tower}» (план).")

        elif kind == "Sell":
            if tower not in placed:
                warnings.append(
                    f"Волна {wave}: нельзя продать «{tower}» — её нет в плане."
                )
            else:
                placed.remove(tower)
                log.append(f"Волна {wave}: продажа «{tower}» (план).")

        elif kind == "Wait":
            log.append(f"Волна {wave}: ожидание.")

        else:
            warnings.append(f"Волна {wave}: неизвестное действие «{kind}».")

    ok = not warnings
    lines = [
        f"Карта: {strategy.get('map', 'не выбрана')}",
        f"Действий: {len(actions)}",
        f"Условный бюджет: {cash}",
        f"Башен осталось в плане: {len(placed)}",
        "Экономика: упрощённая; стоимость башен и боевой баланс не рассчитываются.",
        f"Статус: {'Проверка пройдена' if ok else 'Найдены предупреждения'}",
        "",
        "ПРЕДУПРЕЖДЕНИЯ:",
    ]
    lines += ["• " + item for item in warnings] if warnings else ["Нет."]
    lines += ["", "ЖУРНАЛ:"]
    lines += ["• " + item for item in log] if log else ["Нет действий."]
    return {"ok": ok, "warnings": len(warnings), "text": "\n".join(lines)}
