import asyncio
import datetime
import json
import os
import re
import uuid
from aiohttp import web

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "studio_db.json")

# Catalog of services & technical rules from Studio Andressa D'Alberto
SERVICES_CATALOG = {
    "1": {
        "id": "alongamento",
        "name": "Aplicação de Alongamento + Cutilagem",
        "price": 210.0,
        "duration_min": 120,
        "duration_label": "2 horas",
        "note": "Esmaltação não inclusa (+ R$ 40,00 se desejar).",
    },
    "2": {
        "id": "banho",
        "name": "Banho de Gel em Unhas Naturais + Cutilagem",
        "price": 170.0,
        "duration_min": 120,
        "duration_label": "2 horas",
        "note": "Indicado para unhas fracas/finas. Não inclui alongamento nem esmaltação.",
    },
    "3": {
        "id": "manutencao",
        "name": "Manutenção de Alongamento + Cutilagem",
        "price": 150.0,
        "duration_min": 120,
        "duration_label": "2 horas",
        "note": "Esmaltação não inclusa (+ R$ 40,00 se desejar).",
    },
    "4": {
        "id": "pedicure",
        "name": "Pedicure com Esmaltação em Gel + Cutilagem",
        "price": 110.0,
        "duration_min": 90,
        "duration_label": "1h30",
        "note": "Já inclui esmaltação em gel com secagem em cabine.",
    },
    "5": {
        "id": "manicure",
        "name": "Manicure com Esmaltação em Gel + Cutilagem",
        "price": 105.0,
        "duration_min": 90,
        "duration_label": "1h30",
        "note": "⚠️ Indicada para unhas naturalmente fortes. Para unhas fracas, recomendamos o Banho de Gel + Esmaltação em Gel.",
    },
}

ADDONS_CATALOG = {
    "1": {"name": "Esmaltação em Gel", "price": 40.0},
    "2": {"name": "Decorações & Nail Art", "price": 20.0},
    "3": {"name": "Troca de Formato", "price": 20.0},
    "4": {"name": "Reposição de Unha Quebrada", "price": 10.0},
    "5": {"name": "Remoção de Alongamento sem Cutilagem", "price": 70.0},
}


def load_db() -> dict:
    if os.path.exists(DB_PATH):
        try:
            with open(DB_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    # Default initial state with sample appointments
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    day_after = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
    default_db = {
        "agent_enabled": False,
        "moderator_pin": "1910",
        "client_plan": "Somente Site (Agente Inativo)",
        "owner_phone": "5511986375224",
        "working_hours": {"start": "09:00", "end": "19:00", "slot_step_min": 30},
        "paused_contacts": [],
        "appointments": [
            {
                "id": "ag-101",
                "client_name": "Luiza Barreto",
                "client_phone": "11991234567",
                "service": "Manutenção de Alongamento + Cutilagem",
                "addons": ["Esmaltação em Gel"],
                "date": tomorrow,
                "time": "10:00",
                "duration_min": 120,
                "total_price": 190.0,
                "status": "Confirmado",
                "source": "WhatsApp IA",
                "created_at": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
            },
            {
                "id": "ag-102",
                "client_name": "Maynara Godoy",
                "client_phone": "11987654321",
                "service": "Aplicação de Alongamento + Cutilagem",
                "addons": ["Esmaltação em Gel", "Decorações & Nail Art"],
                "date": day_after,
                "time": "14:00",
                "duration_min": 120,
                "total_price": 270.0,
                "status": "Confirmado",
                "source": "Site + WhatsApp",
                "created_at": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
            },
        ],
        "sessions": {},
        "chat_logs": [],
    }
    save_db(default_db)
    return default_db


def save_db(db: dict):
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def time_to_minutes(t_str: str) -> int:
    h, m = map(int, t_str.split(":"))
    return h * 60 + m


def minutes_to_time(mins: int) -> str:
    return f"{mins // 60:02d}:{mins % 60:02d}"


def get_available_slots(db: dict, date_str: str, duration_min: int = 120) -> list[str]:
    """Calculates available time slots on date_str avoiding overlaps with existing appointments."""
    wh = db.get("working_hours", {"start": "09:00", "end": "19:00", "slot_step_min": 60})
    start_m = time_to_minutes(wh["start"])
    end_m = time_to_minutes(wh["end"])
    step = 60  # Clean hourly slots (09:00, 10:00, 11:00, 13:00, 14:00, 15:00, 16:00, 17:00)

    busy_intervals = []
    for appt in db.get("appointments", []):
        if appt.get("date") == date_str and appt.get("status") != "Cancelado":
            a_start = time_to_minutes(appt["time"])
            a_end = a_start + int(appt.get("duration_min", 120))
            busy_intervals.append((a_start, a_end))

    slots = []
    cur = start_m
    while cur + duration_min <= end_m:
        # Skip lunch hour 12:00
        if cur == 12 * 60:
            cur += step
            continue
        candidate_end = cur + duration_min
        conflict = False
        for b_start, b_end in busy_intervals:
            if max(cur, b_start) < min(candidate_end, b_end):
                conflict = True
                break
        if not conflict:
            slots.append(minutes_to_time(cur))
        cur += step
    return slots


def get_next_available_dates( count: int = 5) -> list[dict]:
    """Returns the next working days (Tuesday to Saturday)."""
    dates = []
    d = datetime.date.today()
    weekdays_pt = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    while len(dates) < count:
        d += datetime.timedelta(days=1)
        if d.weekday() != 6:  # Exclude Sundays
            dates.append({
                "iso": d.isoformat(),
                "label": f"{weekdays_pt[d.weekday()]} ({d.strftime('%d/%m')})",
            })
    return dates


def process_whatsapp_message(db: dict, phone: str, text: str, push_name: str = "Cliente") -> dict:
    """
    Core WhatsApp AI Receptionist & Booking Engine.
    Exclusively controlled by the Moderator (Jonathan).
    The client CANNOT turn it on by herself unless the Moderator activates her subscription.
    """
    clean_text = text.strip()
    lower = clean_text.lower()
    pin = db.get("moderator_pin", "1910")

    # 1. Exclusivo do Moderador (Jonathan) com PIN de segurança
    if lower in [f"#desativar {pin}", f"#bloquear {pin}", f"#desligar {pin}"]:
        db["agent_enabled"] = False
        db["client_plan"] = "Somente Site (Agente Inativo)"
        save_db(db)
        reply = (
            "🔒 *[MODERADOR] Módulo Agente WhatsApp DESATIVADO para este cliente.*\n\n"
            "O site continua funcionando normalmente no modo padrão (direcionando para o WhatsApp manual da cliente), "
            "mas o Agente de IA está bloqueado até você liberar a assinatura."
        )
        log_chat(db, phone, "Moderador Jonathan", clean_text, reply, is_command=True)
        return {"replied": True, "reply": reply, "agent_enabled": False}

    if lower in [f"#ativar {pin}", f"#liberar {pin}", f"#ligar {pin}"]:
        db["agent_enabled"] = True
        db["client_plan"] = "Site + Agente WhatsApp Ativo (Mensalidade Ativa)"
        save_db(db)
        reply = (
            "🔓 *[MODERADOR] Módulo Agente WhatsApp LIBERADO para este cliente!*\n\n"
            "O Agente de Agendamentos automático está ativo para o Studio Andressa D'Alberto."
        )
        log_chat(db, phone, "Moderador Jonathan", clean_text, reply, is_command=True)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    if lower in [f"#situacao {pin}", f"#resumo {pin}"]:
        st = "🟢 LIBERADO (Assinatura Ativa)" if db.get("agent_enabled") else "🔒 BLOQUEADO (Cliente Somente Site)"
        total_appts = len([a for a in db.get("appointments", []) if a.get("status") == "Confirmado"])
        reply = (
            f"🛡️ *Painel do Moderador — Controle de Assinatura*\n\n"
            f"• *Cliente:* Studio Andressa D'Alberto\n"
            f"• *Módulo Agente WhatsApp:* {st}\n"
            f"• *Agendamentos Registrados:* {total_appts}"
        )
        log_chat(db, phone, "Moderador Jonathan", clean_text, reply, is_command=True)
        return {"replied": True, "reply": reply, "agent_enabled": db.get("agent_enabled")}

    # 2. If Global Agent is OFF or this specific contact is paused, do NOT auto-reply!
    if not db.get("agent_enabled", True):
        log_chat(db, phone, push_name, clean_text, "[Agente Desligado — Sem resposta automática]", is_command=False)
        return {
            "replied": False,
            "reason": "Agente está DESLIGADO. Ligue-o no painel ou enviando #ligar.",
            "agent_enabled": False,
        }

    if phone in db.get("paused_contacts", []):
        if lower == "#retomar":
            db["paused_contacts"].remove(phone)
            save_db(db)
        else:
            log_chat(db, phone, push_name, clean_text, "[Conversa em atendimento humano manual]", is_command=False)
            return {"replied": False, "reason": "Contato pausado para atendimento humano.", "agent_enabled": True}

    # 3. Conversational Booking State Machine + Pre-filled Site Message Parser
    sessions = db.setdefault("sessions", {})
    sess = sessions.get(phone, {"step": "welcome", "data": {"name": push_name}})

    # Reset commands
    if lower in ["menu", "oi", "olá", "ola", "começar", "reiniciar", "voltar", "0"]:
        sess = {"step": "welcome", "data": {"name": push_name}}

    # Check if customer came from the Website with a pre-filled service message!
    if "vim pelo site" in lower or "procedimento principal:" in lower or "gostaria de agendar" in lower:
        detected_service = None
        for k, srv in SERVICES_CATALOG.items():
            if srv["name"].lower() in lower or srv["id"] in lower:
                detected_service = srv
                break
        if detected_service:
            sess["data"]["service"] = detected_service["name"]
            sess["data"]["price"] = detected_service["price"]
            sess["data"]["duration_min"] = detected_service["duration_min"]
            sess["data"]["addons"] = []
            # Check if addons are mentioned
            for ak, ad in ADDONS_CATALOG.items():
                if ad["name"].lower() in lower:
                    sess["data"]["addons"].append(ad["name"])
                    sess["data"]["price"] += ad["price"]
            dates = get_next_available_dates(5)
            sess["data"]["available_dates"] = dates
            sess["step"] = "choose_date"
            sessions[phone] = sess
            save_db(db)

            addons_txt = (
                f"\n➕ *Adicionais:* {', '.join(sess['data']['addons'])}"
                if sess["data"]["addons"]
                else ""
            )
            dates_menu = "\n".join([f"*{i+1}* — {d['label']}" for i, d in enumerate(dates)])
            reply = (
                f"Olá, *{push_name}*! ✨ Seja muito bem-vinda ao *Studio Andressa D’Alberto* na Mooca!\n"
                f"Sou a assistente virtual da Andressa e já identifiquei o seu pedido do site:\n\n"
                f"💅 *Serviço:* {detected_service['name']}{addons_txt}\n"
                f"⏱️ *Duração aproximada:* {detected_service['duration_label']}\n"
                f"💰 *Valor estimado:* R$ {sess['data']['price']:.2f}".replace(".", ",")
                + f"\n\n📅 *Escolha o melhor dia para o seu atendimento* (digite o número de 1 a 5):\n\n{dates_menu}\n\n"
                f"_(Ou digite *0* para ver todos os serviços ou *#humano* para aguardar a Andressa)_"
            )
            log_chat(db, phone, push_name, clean_text, reply)
            return {"replied": True, "reply": reply, "agent_enabled": True}

    # Check if client asks for human / Andressa directly
    if any(cmd in lower for cmd in ["#humano", "#andressa", "#atendente", "falar com a andressa", "atendente"]):
        if phone not in db["paused_contacts"]:
            db["paused_contacts"].append(phone)
        save_db(db)
        reply = (
            "Perfeito, lindona! 🌸 Pausei meu atendimento automático aqui para que a *Andressa* "
            "te responda pessoalmente assim que finalizar o procedimento atual na mesa.\n\n"
            "_(Se quiser voltar a agendar comigo depois, basta digitar *#retomar*)_"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    # Check if client asks a technical question about weak nails / gel
    if any(w in lower for w in ["fraca", "fina", "quebradiça", "roída", "roida", "dura quanto", "durabilidade"]):
        reply = (
            "💡 *Dica Técnica do Studio Andressa D’Alberto:*\n\n"
            "• Se suas unhas estão *fracas, finas ou quebradiças*, nós recomendamos o *Banho de Gel (R$ 170,00)* ou o *Alongamento em Gel (R$ 210,00)*, pois eles criam estrutura e proteção!\n"
            "• A *Esmaltação em Gel na unha natural (R$ 105,00)* é indicada apenas para unhas naturalmente fortes e rígidas.\n\n"
            "Deseja agendar um horário? Digite:\n"
            "*1* — Aplicação de Alongamento + Cutilagem (R$ 210)\n"
            "*2* — Banho de Gel em Unhas Naturais + Cutilagem (R$ 170)\n"
            "*3* — Manutenção de Alongamento + Cutilagem (R$ 150)\n"
            "*4* — Pedicure com Esmaltação em Gel (R$ 110)\n"
            "*5* — Manicure com Esmaltação em Gel (R$ 105)"
        )
        sess["step"] = "choose_service"
        sessions[phone] = sess
        save_db(db)
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    step = sess.get("step", "welcome")

    # STEP 1: Welcome & Service Menu
    if step == "welcome":
        sess["step"] = "choose_service"
        sessions[phone] = sess
        save_db(db)
        reply = (
            f"Olá, *{push_name}*! ✨ Seja muito bem-vinda ao *Studio Andressa D’Alberto — Nail Designer* (Mooca, SP)!\n"
            f"_“Unhas que você jamais vai querer esconder.”_ 💅\n\n"
            f"Sou a assistente virtual de agendamentos da Andressa. Qual procedimento você deseja agendar hoje? *(Digite o número de 1 a 5)*:\n\n"
            f"*1* — Aplicação de Alongamento + Cutilagem *(R$ 210,00 | ~2h)*\n"
            f"*2* — Banho de Gel em Unhas Naturais + Cutilagem *(R$ 170,00 | ~2h)*\n"
            f"*3* — Manutenção de Alongamento + Cutilagem *(R$ 150,00 | ~2h)*\n"
            f"*4* — Pedicure com Esmaltação em Gel + Cutilagem *(R$ 110,00 | ~1h30)*\n"
            f"*5* — Manicure com Esmaltação em Gel + Cutilagem *(R$ 105,00 | ~1h30)*\n\n"
            f"🌸 _Atendimento exclusivo para mulheres. Digite o número da opção desejada ou *#humano* para aguardar a Andressa:_"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    # STEP 2: Choose Service -> Ask Add-ons
    if step == "choose_service":
        choice = re.sub(r"[^1-5]", "", clean_text)[:1]
        if choice not in SERVICES_CATALOG:
            reply = (
                "Por favor, digite apenas o *número de 1 a 5* correspondente ao procedimento que você deseja:\n\n"
                "*1* — Alongamento em Gel (R$ 210)\n"
                "*2* — Banho de Gel (R$ 170)\n"
                "*3* — Manutenção de Alongamento (R$ 150)\n"
                "*4* — Pedicure em Gel (R$ 110)\n"
                "*5* — Manicure em Gel (R$ 105)"
            )
            log_chat(db, phone, push_name, clean_text, reply)
            return {"replied": True, "reply": reply, "agent_enabled": True}

        srv = SERVICES_CATALOG[choice]
        sess["data"]["service"] = srv["name"]
        sess["data"]["price"] = srv["price"]
        sess["data"]["duration_min"] = srv["duration_min"]
        sess["data"]["addons"] = []
        sess["step"] = "choose_addons"
        sessions[phone] = sess
        save_db(db)

        reply = (
            f"Excelente escolha! ✨ *{srv['name']}* (R$ {srv['price']:.2f}".replace(".", ",") + f" | {srv['duration_label']}).\n"
            f"📌 _{srv['note']}_\n\n"
            f"Deseja incluir algum *Serviço Adicional*? *(Digite o número ou N para pular)*:\n\n"
            f"*1* — + Esmaltação em Gel *(R$ 40,00)*\n"
            f"*2* — + Decorações / Nail Art *(a partir de R$ 20,00)*\n"
            f"*3* — + Esmaltação em Gel + Nail Art *(+ R$ 60,00)*\n"
            f"*N* — Não adicionar extras, ir direto para escolha do dia 📅"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    # STEP 3: Choose Add-ons -> Show Available Dates
    if step == "choose_addons":
        if "1" in lower:
            sess["data"]["addons"] = ["Esmaltação em Gel"]
            sess["data"]["price"] += 40.0
        elif "2" in lower:
            sess["data"]["addons"] = ["Decorações & Nail Art"]
            sess["data"]["price"] += 20.0
        elif "3" in lower:
            sess["data"]["addons"] = ["Esmaltação em Gel", "Decorações & Nail Art"]
            sess["data"]["price"] += 60.0

        dates = get_next_available_dates(5)
        sess["data"]["available_dates"] = dates
        sess["step"] = "choose_date"
        sessions[phone] = sess
        save_db(db)

        dates_menu = "\n".join([f"*{i+1}* — {d['label']}" for i, d in enumerate(dates)])
        reply = (
            f"Perfeito! Valor atualizado: *R$ {sess['data']['price']:.2f}*".replace(".", ",")
            + f"\n\n📅 *Para qual dia você gostaria de agendar?* (Digite o número de 1 a 5):\n\n{dates_menu}"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    # STEP 4: Choose Date -> Show Live Available Time Slots from DB
    if step == "choose_date":
        idx_str = re.sub(r"[^1-5]", "", clean_text)[:1]
        dates = sess["data"].get("available_dates", get_next_available_dates(5))
        if not idx_str or int(idx_str) > len(dates):
            dates_menu = "\n".join([f"*{i+1}* — {d['label']}" for i, d in enumerate(dates)])
            reply = f"Digite um número de *1 a {len(dates)}* para escolher o dia:\n\n{dates_menu}"
            log_chat(db, phone, push_name, clean_text, reply)
            return {"replied": True, "reply": reply, "agent_enabled": True}

        picked_date = dates[int(idx_str) - 1]
        sess["data"]["date"] = picked_date["iso"]
        sess["data"]["date_label"] = picked_date["label"]

        slots = get_available_slots(db, picked_date["iso"], sess["data"].get("duration_min", 120))
        sess["data"]["available_slots"] = slots
        sess["step"] = "choose_time"
        sessions[phone] = sess
        save_db(db)

        slots_menu = "\n".join([f"*{i+1}* — 🕒 *{s}*" for i, s in enumerate(slots)])
        reply = (
            f"Ótimo! Para *{picked_date['label']}*, consultei a agenda da Andressa e temos estes horários livres:\n\n"
            f"{slots_menu}\n\n"
            f"👉 *Digite o número do horário que fica melhor para você:*"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    # STEP 5: Choose Time -> Ask Client Name to Confirm
    if step == "choose_time":
        slots = sess["data"].get("available_slots", ["09:00", "11:00", "14:00", "16:00"])
        digits = re.findall(r"\d+", clean_text)
        picked_slot = None
        if clean_text in slots:
            picked_slot = clean_text
        elif digits:
            num = int(digits[0])
            if 1 <= num <= len(slots):
                picked_slot = slots[num - 1]

        if not picked_slot:
            slots_menu = "\n".join([f"*{i+1}* — 🕒 *{s}*" for i, s in enumerate(slots)])
            reply = f"Por favor, digite o número correspondente a um dos horários livres:\n\n{slots_menu}"
            log_chat(db, phone, push_name, clean_text, reply)
            return {"replied": True, "reply": reply, "agent_enabled": True}

        sess["data"]["time"] = picked_slot
        sess["step"] = "confirm_name"
        sessions[phone] = sess
        save_db(db)

        reply = (
            f"Horário das *{picked_slot}* pré-reservado! 🎉\n\n"
            f"Para eu finalizar e registrar seu agendamento na agenda da Andressa, digite seu *Nome e Sobrenome*:"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True}

    # STEP 6: Confirm Name -> Save Appointment to DB & Send Confirmation Receipt!
    if step == "confirm_name":
        client_name = clean_text if len(clean_text) >= 2 else push_name
        d = sess["data"]
        new_appt = {
            "id": f"ag-{uuid.uuid4().hex[:6]}",
            "client_name": client_name,
            "client_phone": phone,
            "service": d.get("service", "Aplicação de Alongamento + Cutilagem"),
            "addons": d.get("addons", []),
            "date": d.get("date", datetime.date.today().isoformat()),
            "time": d.get("time", "14:00"),
            "duration_min": d.get("duration_min", 120),
            "total_price": d.get("price", 210.0),
            "status": "Confirmado",
            "source": "WhatsApp IA",
            "created_at": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
        }
        db.setdefault("appointments", []).insert(0, new_appt)
        # Reset session
        sessions[phone] = {"step": "welcome", "data": {"name": client_name}}
        save_db(db)

        addons_line = f"\n➕ *Adicionais:* {', '.join(new_appt['addons'])}" if new_appt["addons"] else ""
        reply = (
            f"✅ *AGENDAMENTO CONFIRMADO — STUDIO ANDRESSA D’ALBERTO* ✨\n\n"
            f"👩🏻 *Cliente:* {client_name}\n"
            f"💅 *Procedimento:* {new_appt['service']}{addons_line}\n"
            f"📅 *Data:* {d.get('date_label', new_appt['date'])}\n"
            f"🕒 *Horário:* {new_appt['time']}\n"
            f"💰 *Valor Estimado:* R$ {new_appt['total_price']:.2f}".replace(".", ",")
            + f"\n📍 *Local:* Região da Rua da Mooca — Mooca, São Paulo/SP\n\n"
            f"☕ _Seu momento de autocuidado já está reservado na nossa agenda! Qualquer dúvida ou se precisar reagendar, basta mandar mensagem aqui. Te esperamos com um cafezinho fresquinho!_ 🩷"
        )
        log_chat(db, phone, push_name, clean_text, reply)
        return {"replied": True, "reply": reply, "agent_enabled": True, "appointment": new_appt}

    return {"replied": False, "agent_enabled": True}


def log_chat(db: dict, phone: str, name: str, incoming: str, outgoing: str, is_command: bool = False):
    logs = db.setdefault("chat_logs", [])
    logs.insert(0, {
        "time": datetime.datetime.now().strftime("%H:%M:%S"),
        "phone": phone,
        "name": name,
        "incoming": incoming,
        "outgoing": outgoing,
        "is_command": is_command,
    })
    db["chat_logs"] = logs[:60]
    save_db(db)


# ==================== HTTP ROUTES ====================

async def handle_status(request: web.Request) -> web.Response:
    db = load_db()
    return web.json_response({
        "agent_enabled": db.get("agent_enabled", True),
        "working_hours": db.get("working_hours"),
        "paused_contacts": db.get("paused_contacts", []),
        "appointments": db.get("appointments", []),
        "chat_logs": db.get("chat_logs", []),
    })


async def handle_toggle(request: web.Request) -> web.Response:
    db = load_db()
    body = await request.json()
    if "agent_enabled" in body:
        db["agent_enabled"] = bool(body["agent_enabled"])
    else:
        db["agent_enabled"] = not db.get("agent_enabled", True)

    state_label = "LIGADO 🟢" if db["agent_enabled"] else "DESLIGADO 🔴"
    log_chat(
        db,
        "PAINEL-ADMIN",
        "Controle Andressa",
        f"Interruptor alterado para: {state_label}",
        f"Agente de WhatsApp agora está {state_label}",
        is_command=True,
    )
    save_db(db)
    return web.json_response({"ok": True, "agent_enabled": db["agent_enabled"]})


async def handle_slots(request: web.Request) -> web.Response:
    db = load_db()
    date_str = request.query.get("date") or (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    duration = int(request.query.get("duration", "120"))
    slots = get_available_slots(db, date_str, duration)
    return web.json_response({"date": date_str, "slots": slots, "agent_enabled": db.get("agent_enabled", True)})


async def handle_create_appointment(request: web.Request) -> web.Response:
    db = load_db()
    body = await request.json()
    new_appt = {
        "id": f"ag-{uuid.uuid4().hex[:6]}",
        "client_name": body.get("client_name", "Cliente Site"),
        "client_phone": body.get("client_phone", ""),
        "service": body.get("service", "Aplicação de Alongamento + Cutilagem"),
        "addons": body.get("addons", []),
        "date": body.get("date", (datetime.date.today() + datetime.timedelta(days=1)).isoformat()),
        "time": body.get("time", "14:00"),
        "duration_min": int(body.get("duration_min", 120)),
        "total_price": float(body.get("total_price", 210.0)),
        "status": "Confirmado",
        "source": body.get("source", "Site Oficial"),
        "created_at": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
    }
    db.setdefault("appointments", []).insert(0, new_appt)
    save_db(db)
    return web.json_response({"ok": True, "appointment": new_appt})


async def handle_delete_appointment(request: web.Request) -> web.Response:
    db = load_db()
    appt_id = request.match_info.get("id")
    db["appointments"] = [a for a in db.get("appointments", []) if a.get("id") != appt_id]
    save_db(db)
    return web.json_response({"ok": True})


async def handle_whatsapp_webhook(request: web.Request) -> web.Response:
    """
    Universal webhook endpoint: accepts messages from our WhatsApp Simulator,
    WhatsApp Web Bridge, Evolution API, or Z-API.
    """
    db = load_db()
    body = await request.json()

    # Support direct format {"phone": "...", "text": "...", "name": "..."} AND Evolution API format
    phone = body.get("phone") or body.get("from") or "11999990000"
    text = body.get("text") or body.get("message") or ""
    name = body.get("name") or body.get("pushName") or "Cliente WhatsApp"

    if "data" in body and isinstance(body["data"], dict):
        # Evolution API payload compatibility
        d = body["data"]
        key = d.get("key", {})
        if key.get("fromMe") and not text.startswith("#"):
            return web.json_response({"ok": True, "ignored": "fromMe"})
        phone = key.get("remoteJid", phone).split("@")[0]
        name = d.get("pushName", name)
        msg_obj = d.get("message", {})
        text = msg_obj.get("conversation") or msg_obj.get("extendedTextMessage", {}).get("text") or text

    result = process_whatsapp_message(db, phone, text, name)
    return web.json_response(result)


async def handle_reset_sim(request: web.Request) -> web.Response:
    db = load_db()
    phone = request.query.get("phone", "11999990000")
    if "sessions" in db and phone in db["sessions"]:
        del db["sessions"][phone]
        save_db(db)
    return web.json_response({"ok": True})


async def handle_admin_page(request: web.Request) -> web.FileResponse:
    return web.FileResponse(os.path.join(BASE_DIR, "admin.html"))


async def handle_index_page(request: web.Request) -> web.FileResponse:
    return web.FileResponse(os.path.join(BASE_DIR, "index.html"))


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", handle_index_page)
    app.router.add_get("/moderador", handle_admin_page)
    app.router.add_get("/admin", handle_admin_page)
    app.router.add_get("/api/status", handle_status)
    app.router.add_post("/api/toggle", handle_toggle)
    app.router.add_get("/api/slots", handle_slots)
    app.router.add_post("/api/appointments", handle_create_appointment)
    app.router.add_delete("/api/appointments/{id}", handle_delete_appointment)
    app.router.add_post("/api/whatsapp/webhook", handle_whatsapp_webhook)
    app.router.add_post("/api/whatsapp/reset", handle_reset_sim)
    app.router.add_static("/", BASE_DIR, show_index=True)
    return app


if __name__ == "__main__":
    print("Starting Studio Andressa D'Alberto Server + WhatsApp Booking Agent on http://127.0.0.1:8090 ...")
    web.run_app(create_app(), host="127.0.0.1", port=8090)
