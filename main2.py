import json
import os
from zhipuai import ZhipuAI
from openai import OpenAI

# ====================== Obtain the project root directory ======================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ====================== ZhiPuAI Configuration ======================
ZHIPU_API_KEY = "90d8634d218d4f8eb38d549217d5f4d8.xDEjyRfAio1cGGDu"  # API Key
WEATHER_CACHE_FILE = os.path.join(BASE_DIR, "data", "weather.json")

# ====================== Step 1: Define the base class of the agent ======================
class BaseAgent:
    """The base class for all agents"""
    def __init__(self, name):
        self.name = name
        self.confidence = 0.0
        self.reasoning = []
        self.result = False
        self.suggestion = ""
        self.data = {}
        self.agent_reports = {}

    def perceive(self, data):
        self.data = data
        self.reasoning.append(f"[{self.name}] Perceived input data: {data}")

    def reason(self):
        raise NotImplementedError
    
    def interact(self, other_agent, request):
        self.reasoning.append(f"[{self.name}] Request to {other_agent.name}: {request}")
        return other_agent.provide_data(request)
    
    def provide_data(self, request):
        self.reasoning.append(f"[{self.name}] Respond to request: {request}")
        return self.data
    
    def get_report(self):
        return {
            "agent_name": self.name,
            "confidence": round(self.confidence, 2),
            "reasoning": self.reasoning,
            "result": self.result,
            "suggestion": self.suggestion
        }

# ======================Step 2: Weather Intelligence Agent (AI priority + IF-THEN backup)======================
class WeatherAgent(BaseAgent):
    def __init__(self):
        super().__init__("Weather_Evaluation_Agent")
        self.client = ZhipuAI(api_key=ZHIPU_API_KEY)
        self.model = "glm-4-flash"
        
        # IF-THEN
        self.safety_rules = {
            "wave_height": {"max": 1.5, "min": 0, "weight": 0.35},
            "wind_speed": {"max": 10, "min": 0, "weight": 0.30},
            "visibility": {"min": 500, "max": 10000, "weight": 0.20},
            "water_temp": {"min": 18, "max": 35, "weight": 0.15}
        }

    def _load_weather_data(self, time_slot):
        """Load the weather data at a specified time point from the cache file"""
        try:
            with open(WEATHER_CACHE_FILE, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
            
            for hour_data in cache_data.get('weather_data', {}).get('hours', []):
                if hour_data.get('time') == time_slot:
                    return {
                        "wave_height": hour_data.get('waveHeight', {}).get('sg', 0),
                        "wind_speed": hour_data.get('windSpeed', {}).get('sg', 0),
                        "visibility": hour_data.get('visibility', {}).get('sg', 0) * 1000,
                        "water_temperature": hour_data.get('waterTemperature', {}).get('sg', 0),
                        "cloud_cover": hour_data.get('cloudCover', {}).get('sg', 0),
                        "air_temperature": hour_data.get('airTemperature', {}).get('sg', 0),
                        "site": cache_data.get('site', 'Unknown'),
                        "full_data": hour_data
                    }
            return None
        except Exception as e:
            self.reasoning.append(f"[{self.name}] Failed to load weather data: {e}")
            return None

    def _get_tide_context(self, date):
        """Obtain the context of tidal data"""
        try:
            with open(WEATHER_CACHE_FILE, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
            
            day_tides = [t for t in cache_data.get('tide_data', {}).get('data', []) if date in t.get('time', '')]
            if day_tides:
                tide_str = "\n".join([f"- {t['time']}: {t['type']} tide, height={t['height']:.2f}m" for t in day_tides])
                return f"Current tide:\n{tide_str}"
            return "No tidal data"
        except:
            return "No tidal data"

    def _call_ai_agent(self, weather_data, time_slot):
        """Invoke ZhipuAI for weather assessment"""
        try:
            tide_context = self._get_tide_context(time_slot[:10])
            
            prompt = f"""You are a professional diving safety assessment expert. Based on the following marine environment data, evaluate whether diving is suitable at the specified time.

【Dive Site】：{weather_data.get('site', 'Unknown')}
【Time Slot】：{time_slot}
【Real-time Marine Indicators】：
- Wave Height：{weather_data.get('wave_height', 'N/A')} meters
- Wind Speed：{weather_data.get('wind_speed', 'N/A')} m/s
- Visibility：{weather_data.get('visibility', 'N/A')} meters
- Water Temperature：{weather_data.get('water_temperature', 'N/A')} ℃
- Air Temperature：{weather_data.get('air_temperature', 'N/A')} ℃
- Cloud Cover：{weather_data.get('cloud_cover', 'N/A')}%

【Tide Reference】：
{tide_context}

Please strictly output the evaluation result in the following JSON format：
{{
    "is_suitable": true/false,
    "confidence": 0.0-1.0,
    "reason": "Brief evaluation conclusion",
    "advice": "Specific diving advice",
    "risk_factors": ["risk factor 1", "risk factor 2"]
}}

Evaluation criteria：
1. Wave Height > 1.5 meters -> not suitable for diving
2. Wind Speed > 10 m/s -> not suitable for diving  
3. Visibility < 500 meters -> not suitable for diving
4. Water Temperature < 18℃ or > 35℃ -> not suitable for diving
5. Comprehensive consideration of all factors for final judgment
Remember: Respond in English only!
"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                top_p=0.7
            )
            
            content = response.choices[0].message.content.strip()
            content = content.replace("```json", "").replace("```", "").strip()
            result = json.loads(content)
            
            self.result = result.get("is_suitable", False)
            self.confidence = result.get("confidence", 0.5)
            self.suggestion = f"【AI Evaluation】{result.get('reason', '')}\n\nSuggestion：{result.get('advice', '')}"
            if result.get('risk_factors'):
                self.suggestion += f"\n\nrisk factors：{', '.join(result['risk_factors'])}"
            
            self.reasoning.append(f"[{self.name}] AI evaluation completed: suitable={self.result}, confidence={self.confidence}")
            return True
            
        except Exception as e:
            self.reasoning.append(f"[{self.name}] AI call failed: {e}，Enable IF-THEN hard logic evaluation")
            return False

    def _if_then_evaluate(self, weather_data):
        """IF-THEN"""
        if not weather_data:
            self.result = False
            self.confidence = 0.0
            self.suggestion = "Unable to obtain weather data, unable to make an assessment"
            self.reasoning.append(f"[{self.name}] No weather data available")
            return
        
        score = 100
        risks = []
        
        wave = weather_data.get('wave_height', 0)
        if wave > self.safety_rules["wave_height"]["max"]:
            penalty = min(40, (wave - self.safety_rules["wave_height"]["max"]) * 20)
            score -= penalty
            risks.append(f"Wave height{wave:.1f}m Exceeding the limit（Safety limit≤{self.safety_rules['wave_height']['max']}m）")
            self.reasoning.append(f"[{self.name}] Wave height {wave}m exceeds limit, penalty {penalty}")
        elif wave > 1.0:
            penalty = (wave - 1.0) * 10
            score -= penalty
            self.reasoning.append(f"[{self.name}] Wave height {wave}m is high, penalty {penalty}")
        
        wind = weather_data.get('wind_speed', 0)
        if wind > self.safety_rules["wind_speed"]["max"]:
            penalty = min(30, (wind - self.safety_rules["wind_speed"]["max"]) * 6)
            score -= penalty
            risks.append(f"Wind speed{wind:.1f}m/s Exceeding the limit（Safety limit≤{self.safety_rules['wind_speed']['max']}m/s）")
            self.reasoning.append(f"[{self.name}] Wind speed {wind}m/s exceeds limit, penalty {penalty}")
        elif wind > 6:
            penalty = (wind - 6) * 5
            score -= penalty
            self.reasoning.append(f"[{self.name}] Wind speed {wind}m/s is high, penalty {penalty}")
        
        visibility = weather_data.get('visibility', 10000)
        if visibility < self.safety_rules["visibility"]["min"]:
            penalty = min(30, (self.safety_rules["visibility"]["min"] - visibility) / 20)
            score -= penalty
            risks.append(f"Visibility{visibility:.0f}m insufficient（Safety limit≥{self.safety_rules['visibility']['min']}m）")
            self.reasoning.append(f"[{self.name}] Visibility {visibility}m insufficient, penalty {penalty}")
        
        temp = weather_data.get('water_temperature', 25)
        if temp < self.safety_rules["water_temp"]["min"]:
            penalty = min(25, (self.safety_rules["water_temp"]["min"] - temp) * 3)
            score -= penalty
            risks.append(f"water temperture{temp:.1f}℃ is low（Safety limit≥{self.safety_rules['water_temp']['min']}℃）")
            self.reasoning.append(f"[{self.name}] Water temperature {temp}C too low, penalty {penalty}")
        elif temp > self.safety_rules["water_temp"]["max"]:
            penalty = min(25, (temp - self.safety_rules["water_temp"]["max"]) * 2)
            score -= penalty
            risks.append(f"water temperture{temp:.1f}℃ is high（Safety limit≤{self.safety_rules['water_temp']['max']}℃）")
            self.reasoning.append(f"[{self.name}] Water temperature {temp}C too high, penalty {penalty}")
        
        score = max(0, min(100, score))
        self.confidence = score / 100
        self.result = score >= 70
        
        if self.result:
            self.suggestion = f"[IF-THEN Evaluation] Weather conditions are generally safe, safety score: {score:.1f}/100"
            if risks:
                self.suggestion += f"\nNotice：{'; '.join(risks)}"
        else:
            self.suggestion = f"[IF-THEN Evaluation] Weather conditions are NOT suitable for diving, safety score: {score:.1f}/100\nRisks: {'; '.join(risks)}"
        
        self.reasoning.append(f"[{self.name}] IF-THEN evaluation completed: score={score:.1f}, result={self.result}")

    def reason(self):
        """Main reasoning entry: Priority AI. If fails, then IF-THEN."""
        time_slot = self.data.get("time_slot")
        
        if not time_slot:
            self.result = False
            self.confidence = 0.0
            self.suggestion = "No specific time has been chosen, so the weather cannot be evaluated."
            self.reasoning.append(f"[{self.name}] No time slot selected")
            return
        
        weather_data = self._load_weather_data(time_slot)
        if not weather_data:
            self.result = False
            self.confidence = 0.0
            self.suggestion = f"Unable to obtain the weather date in {time_slot}"
            self.reasoning.append(f"[{self.name}] Cannot load weather data for {time_slot}")
            return
        
        self.reasoning.append(f"[{self.name}] Loaded weather data: wave={weather_data['wave_height']}m, wind={weather_data['wind_speed']}m/s, vis={weather_data['visibility']}m, temp={weather_data['water_temperature']}C")
        
        ai_success = self._call_ai_agent(weather_data, time_slot)
        
        if not ai_success:
            self._if_then_evaluate(weather_data)

# ====================== Step 3: Healthy Intelligent Agent ======================
class HealthAgent(BaseAgent):
    def __init__(self):
        super().__init__("Health_Evaluation_Agent")
        self.client = ZhipuAI(api_key=ZHIPU_API_KEY)
        self.model = "glm-4-flash"
        
        self.health_rules = {
            "age": {"min": 18, "max": 45, "weight": 0.2},
            "systolic_bp": {"min": 90, "max": 140, "weight": 0.2},
            "diastolic_bp": {"min": 60, "max": 90, "weight": 0.2},
            "heart_rate": {"min": 50, "max": 100, "weight": 0.2},
            "medical_history": {"weight": 0.2}
        }

    def reason(self):
        d = self.data
        systolic_bp = d["systolic_bp"]
        diastolic_bp = d["diastolic_bp"]
        heart_rate = d["heart_rate"]
        age = d["age"]
        medical_history = d["medical_history"]
        
        prompt = (
    "You are a professional diving medicine and safety assessment expert.\n"
    f"Age：{age} years\n"
    f"Medical History：{medical_history}\n"
    f"Systolic BP：{systolic_bp} mmHg\n"
    f"Diastolic BP：{diastolic_bp} mmHg\n"
    f"Resting Heart Rate：{heart_rate} bpm\n\n"
    "Please strictly output in JSON format, including：\n"
    "- is_suitable: true/false\n"
    "- confidence: 0~1\n"
    "- reason: Brief conclusion\n"
    "- advice: Specific health advice for diving"
    "Remember: Respond in English only!"
)
        
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            content = resp.choices[0].message.content.strip()
            content = content.replace("```json", "").replace("```", "").strip()
            res = json.loads(content)
            
            self.result = res["is_suitable"]
            self.confidence = res["confidence"]
            self.suggestion = f"{res['reason']}\n\n【Diving Health Tips】\n{res['advice']}"
            
        except Exception as e:
            score = 100
            self.reasoning.append(f"[{self.name}] AI abnormality, activate rule scoring")
            
            rule = self.health_rules["age"]
            if age < rule["min"] or age > rule["max"]:
                dev = abs(age - rule["max"]) if age > rule["max"] else abs(rule["min"] - age)
                penalty = dev * 2
                score -= penalty * rule["weight"]
                self.reasoning.append(f"Abnormal age {age}，Point deduction {penalty * rule['weight']:.1f}")
            
            rule = self.health_rules["systolic_bp"]
            if systolic_bp < rule["min"] or systolic_bp > rule["max"]:
                dev = max(systolic_bp - rule["max"], rule["min"] - systolic_bp)
                penalty = dev * 2
                score -= penalty * rule["weight"]
                self.reasoning.append(f"Abnormal systolic blood pressure {systolic_bp}，Point deduction {penalty * rule['weight']:.1f}")
            
            rule = self.health_rules["diastolic_bp"]
            if diastolic_bp < rule["min"] or diastolic_bp > rule["max"]:
                dev = max(diastolic_bp - rule["max"], rule["min"] - diastolic_bp)
                penalty = dev * 2
                score -= penalty * rule["weight"]
                self.reasoning.append(f"Abnormal diastolic blood pressure {diastolic_bp}，Point deduction {penalty * rule['weight']:.1f}")
            
            rule = self.health_rules["heart_rate"]
            if heart_rate < rule["min"] or heart_rate > rule["max"]:
                dev = max(heart_rate - rule["max"], rule["min"] - heart_rate)
                penalty = dev * 2
                score -= penalty * rule["weight"]
                self.reasoning.append(f"Abnormal heart rate {heart_rate}，Point deduction {penalty * rule['weight']:.1f}")
            
            rule = self.health_rules["medical_history"]
            history = medical_history.strip().lower()
            high_risk = ["Heart disease", "Asthma", "Epilepsy", "Pneumothorax", "Cerebral infarction", "Otitis media"]
            if any(kw in history for kw in high_risk):
                penalty = 40
                score -= penalty * rule["weight"]
                self.reasoning.append(f"High-risk medical history，Point deduction {penalty * rule['weight']:.1f}")
            elif history not in ["", "无", "none"]:
                penalty = 10
                score -= penalty * rule["weight"]
                self.reasoning.append(f"Previous medical history，Point deduction {penalty * rule['weight']:.1f}")
            
            score = max(score, 0)
            self.confidence = score / 100
            self.result = score >= 85
            self.suggestion =  f"Health safety score: {score:.1f}, {'Suitable for diving' if self.result else 'NOT suitable for diving'}"

# ====================== Step 4: Inventory Agent ======================
class InventoryAgent(BaseAgent):
    def __init__(self):
        super().__init__("Equipment_Inventory_Agent")
        self.min_oxygen = 2
        self.min_suit = 2
        self.min_flipper = 2

    def reason(self):
        date = self.data["date"]
        inventory_data = self.load_inventory_data(date)
        
        if not inventory_data:
            self.result = False
            self.confidence = 1.0
            self.suggestion = "No inventory data for this date, cannot evaluate"
            self.reasoning.append(f"[{self.name}] No inventory data found for {date}")
            return
        
        self.reasoning.append(f"[{self.name}] Inventory thresholds: Oxygen≥{self.min_oxygen}, Suit≥{self.min_suit}, Flipper≥{self.min_flipper}")
        
        oxygen_left = inventory_data.get("oxygen_tank", 0)
        suit_left = inventory_data.get("suit", 0)
        flipper_left = inventory_data.get("flipper", 0)
        
        oxygen_ok = oxygen_left >= self.min_oxygen
        suit_ok = suit_left >= self.min_suit
        flipper_ok = flipper_left >= self.min_flipper
        
        self.result = oxygen_ok and suit_ok and flipper_ok and inventory_data.get("available", False)
        self.confidence = 1.0 if self.result else 0.9
        
        status_parts = []
        status_parts.append(f"Oxygen: {oxygen_left}/{self.min_oxygen} {'✓' if oxygen_ok else '✗'}")
        status_parts.append(f"Suit: {suit_left}/{self.min_suit} {'✓' if suit_ok else '✗'}")
        status_parts.append(f"Flipper: {flipper_left}/{self.min_flipper} {'✓' if flipper_ok else '✗'}")
        
        self.suggestion = f"Inventory status: {' | '.join(status_parts)}"
        if self.result:
            self.suggestion += " → Inventory sufficient for booking"
        else:
            self.suggestion += " → Inventory insufficient for booking"
        
        if oxygen_left > 0 and oxygen_left < self.min_oxygen:
            self.suggestion += f" | Alert: Only {oxygen_left} oxygen tanks left!"
        if suit_left > 0 and suit_left < self.min_suit:
            self.suggestion += f" | Alert: Only {suit_left} suits left!"
        if flipper_left > 0 and flipper_left < self.min_flipper:
            self.suggestion += f" | Alert: Only {flipper_left} flippers left!"
        
        self.reasoning.append(f"[{self.name}] Inventory evaluation result: {self.result}")
        self.current_inventory = inventory_data

    def load_inventory_data(self, date):
        path = os.path.join(BASE_DIR, "data", "inventory.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                all_data = json.load(f)
            return all_data.get(date, {})
        except:
            return {}
    
    def deduct_inventory(self, date, quantity=1):
        path = os.path.join(BASE_DIR, "data", "inventory.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                all_data = json.load(f)
            
            if date in all_data:
                current_oxygen = all_data[date].get("oxygen_tank", 0)
                current_suit = all_data[date].get("suit", 0)
                current_flipper = all_data[date].get("flipper", 0)
                
                new_oxygen = max(0, current_oxygen - quantity)
                new_suit = max(0, current_suit - quantity)
                new_flipper = max(0, current_flipper - quantity)
                
                all_data[date]["oxygen_tank"] = new_oxygen
                all_data[date]["suit"] = new_suit
                all_data[date]["flipper"] = new_flipper
                
                all_data[date]["available"] = (new_oxygen >= self.min_oxygen and 
                                                new_suit >= self.min_suit and 
                                                new_flipper >= self.min_flipper)
                
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(all_data, f, indent=2, ensure_ascii=False)
                
                return True, f"Updated: Oxygen {current_oxygen}→{new_oxygen}, Suit {current_suit}→{new_suit}, Flipper {current_flipper}→{new_flipper}"
            return False, "Date not found"
        except Exception as e:
            return False, str(e)

# ====================== Step 5: Coordinate the intelligent agents ======================
class OrchestratorAgent(BaseAgent):
    def __init__(self):
        super().__init__("Decision_Coordinator_Agent")

    def reason(self):
        agents = self.data.get("agents", [])
        self.reasoning.append(f"[{self.name}] Start coordinating {len(agents)} agents' decisions")
        
        agent_reports = {}
        all_pass = True
        
        for agent in agents:
            report = agent.get_report()
            agent_reports[agent.name] = report
            if not report["result"]:
                all_pass = False
                self.reasoning.append(f"[{self.name}] Found {agent.name} decision failed: {report['suggestion']}")
            else:
                self.reasoning.append(f"[{self.name}] {agent.name} decision passed (confidence: {report['confidence']})")
        
        if agent_reports:
            total_confidence = sum([r["confidence"] for r in agent_reports.values()])
            self.confidence = total_confidence / len(agent_reports)
        else:
            self.confidence = 0.0
        
        self.result = all_pass
        
        if self.result:
            self.suggestion = "✅ All evaluations passed, you can book diving equipment normally!"
        else:
            fail_reasons = [f"{name}: {r['suggestion']}" for name, r in agent_reports.items() if not r["result"]]
            self.suggestion = f"❌ Booking failed, reasons: {'; '.join(fail_reasons)}"
        
        self.reasoning.append(f"[{self.name}] Overall confidence: {self.confidence:.2f}, Final decision: {self.result}")
        
        self.agent_reports = agent_reports
        self.agent_reports[self.name] = self.get_report()

# ====================== Step 6: Dispatching Entry ======================
def run_agent_system(user_id, date, time_slot, systolic_bp, diastolic_bp, heart_rate, age, medical_history, should_deduct=False):
    """Start the multi-agent system"""
    weather_agent = WeatherAgent()
    health_agent = HealthAgent()
    inventory_agent = InventoryAgent()
    orchestrator_agent = OrchestratorAgent()

    weather_agent.perceive({"date": date, "time_slot": time_slot})
    weather_agent.reason()

    health_agent.perceive({
        "systolic_bp": systolic_bp,
        "diastolic_bp": diastolic_bp,
        "heart_rate": heart_rate,
        "age": age,
        "medical_history": medical_history
    })
    health_agent.reason()

    inventory_agent.perceive({"date": date})
    inventory_agent.reason()

    orchestrator_agent.perceive({"agents": [weather_agent, health_agent, inventory_agent]})
    orchestrator_agent.reason()

    inventory_updated = False
    inventory_update_message = ""
    if orchestrator_agent.result and should_deduct:
        success, msg = inventory_agent.deduct_inventory(date, quantity=1)
        inventory_updated = success
        inventory_update_message = msg

    return {
        "user_id": user_id,
        "date": date,
        "time_slot": time_slot,
        "final_result": orchestrator_agent.result,
        "final_suggestion": orchestrator_agent.suggestion,
        "final_confidence": orchestrator_agent.confidence,
        "agent_details": orchestrator_agent.agent_reports,
        "inventory_updated": inventory_updated,
        "inventory_update_message": inventory_update_message
    }


if __name__ == "__main__":
    result = run_agent_system("user_001", "2026-04-02", "2026-04-02T10:00:00+00:00",
                               systolic_bp=120, diastolic_bp=80, 
                               heart_rate=70, age=30, 
                               medical_history="none", should_deduct=False)
    print(json.dumps(result, indent=2, ensure_ascii=False))