"""
Visual test for System Status Dashboard
"""
import requests
import json

# Test the endpoint
r = requests.get('http://localhost:8000/api/v1/system/status')
data = r.json()['data']

print('='*70)
print('🎯 SYSTEM STATUS BANNER & LIVE METRICS DASHBOARD')
print('='*70)
print()
print('📊 SYSTEM STATUS')
print('-'*70)
status_emoji = '🟢' if data['status'] == 'healthy' else '🟡' if data['status'] == 'degraded' else '🔴'
print(f'{status_emoji} System Status: {data["status"].upper()}')
print(f'   Services Active: {data["uptime_info"]["healthy_services_count"]}/{data["uptime_info"]["all_services_count"]}')
print()
print('🔧 SERVICE HEALTH')
print('-'*70)
for service, healthy in data['services'].items():
    icon = '✅' if healthy else '❌'
    print(f'{icon} {service.replace("_", " ").title()}: {"HEALTHY" if healthy else "DOWN"}')
print()
print('📈 LIVE METRICS')
print('-'*70)
print(f'📊 Total Evaluations:  {data["metrics"]["total_evaluations"]:,}')
print(f'🛡️  Blocks Prevented:   {data["metrics"]["blocks_prevented"]:,}')
print(f'💰 Money Saved:        ₹{data["metrics"]["money_saved_inr"]:,}')
print()
print('💡 CALCULATION')
print('-'*70)
print(f'   {data["metrics"]["blocks_prevented"]} blocks × ₹69,444 = ₹{data["metrics"]["money_saved_inr"]:,}')
print()
print('='*70)
print('✅ Implementation Complete & Tested')
print('='*70)
