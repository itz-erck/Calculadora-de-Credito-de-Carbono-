from flask import Flask, render_template, request

app = Flask(__name__)

# ----- FATORES DE EMISSÃO -----
EMISSION_FACTORS = {
    "electricity_kg_per_kwh": 0.475,  # IEA 2024
    "gasoline_kg_per_l": 2.31,        # IPCC 2006
    "diesel_kg_per_l": 2.54,          # IPCC 2006
    "lpg_kg_per_l": 1.66,             # IPCC 2006
    "waste_kg_per_kg": 0.1,           # IPCC 2006
}

# ----- FUNÇÕES -----
def kg_to_tonnes(kg):
    return kg / 1000.0

def calc_electricity(kwh, factor=None):
    f = factor if factor is not None else EMISSION_FACTORS["electricity_kg_per_kwh"]
    return kwh * f

def calc_fuel(liters, fuel_type="gasoline", factor=None):
    key = f"{fuel_type}_kg_per_l"
    if key not in EMISSION_FACTORS:
        raise ValueError(f"Tipo de combustível desconhecido: {fuel_type}")
    f = factor if factor is not None else EMISSION_FACTORS[key]
    return liters * f

def calc_vehicle_km(km, consumption_l_per_100km=8.0, fuel_type="gasoline", factor=None):
    liters = (consumption_l_per_100km / 100.0) * km
    return calc_fuel(liters, fuel_type=fuel_type, factor=factor)

def calc_waste(kg_waste, factor=None):
    f = factor if factor is not None else EMISSION_FACTORS["waste_kg_per_kg"]
    return kg_waste * f

def calc_flight(km, flight_type="medio", factor=None):
    default_factors = {"curto": 0.15, "medio": 0.11, "longo": 0.09}
    f = factor if factor is not None else default_factors.get(flight_type, 0.11)
    return km * f

def credits_and_cost(total_kg, price_per_tonne=50.0):
    total_t = kg_to_tonnes(total_kg)
    credits = total_t
    cost = credits * price_per_tonne
    return credits, cost


# ----- ROTAS FLASK -----
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/calcular", methods=["POST"])
def calcular():
    tipo = request.form.get("tipo", "")
    total_kg = 0
    detalhes = ""

    try:
        if tipo == "eletricidade":
            kwh = float(request.form.get("valor", 0))
            factor = request.form.get("fator")
            factor = float(factor) if factor not in (None, "") else None
            total_kg = calc_electricity(kwh, factor)
            detalhes = f"{kwh} kWh → {total_kg:.2f} kg CO2e"

        elif tipo == "combustivel":
            fuel = request.form.get("subtipo", "")
            if not fuel:
                raise ValueError("Subtipo de combustível não informado.")
            litros = float(request.form.get("valor", 0))
            factor = request.form.get("fator")
            factor = float(factor) if factor not in (None, "") else None
            total_kg = calc_fuel(litros, fuel, factor)
            detalhes = f"{litros} L de {fuel} → {total_kg:.2f} kg CO2e"

        elif tipo == "veiculo":
            km = float(request.form.get("valor", 0))
            cons = float(request.form.get("consumo", 0))
            fuel = request.form.get("subtipo", "")
            if not fuel:
                raise ValueError("Subtipo de combustível não informado para veículo.")
            factor = request.form.get("fator")
            factor = float(factor) if factor not in (None, "") else None
            total_kg = calc_vehicle_km(km, cons, fuel, factor)
            detalhes = f"{km} km com {fuel} ({cons} L/100km) → {total_kg:.2f} kg CO2e"

        elif tipo == "residuos":
            kgw = float(request.form.get("valor", 0))
            factor = request.form.get("fator")
            factor = float(factor) if factor not in (None, "") else None
            total_kg = calc_waste(kgw, factor)
            detalhes = f"{kgw} kg de resíduos → {total_kg:.2f} kg CO2e"

        elif tipo == "voo":
            km = float(request.form.get("valor", 0))
            voo_tipo = request.form.get("subtipo", "")
            if not voo_tipo:
                raise ValueError("Tipo de voo (curto/medio/longo) não informado.")
            factor = request.form.get("fator")
            factor = float(factor) if factor not in (None, "") else None

            total_kg = calc_flight(km, voo_tipo, factor)
            detalhes = f"{km} km de voo ({voo_tipo}) → {total_kg:.2f} kg CO2e"

        else:
            raise ValueError("Tipo de cálculo inválido ou não informado.")

        credits, cost = credits_and_cost(total_kg)
        return render_template("resultado.html",
                               tipo=tipo,
                               detalhes=detalhes,
                               total_kg=total_kg,
                               total_t=kg_to_tonnes(total_kg),
                               credits=credits,
                               cost=cost)
    except Exception as e:
        return f"Erro durante o cálculo: {e}"

if __name__ == "__main__":
    app.run(debug=True)
