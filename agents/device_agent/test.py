import json

from agents.device_agent.agent import DeviceAgent


def main():

    state = {

        "device": {

            "device_id": "DEV001",

            "device_type": "Android",

            "os_version": "Android 14",

            "app_version": "3.5.0",

            "vpn": True,

            "proxy": False,

            "rooted": False,

            "emulator": False,

            "first_seen": True,

            "failed_login_attempts": 5,

            "location": "Chennai",

            "ip_address": "49.xxx.xxx.xxx"
        }

    }

    agent = DeviceAgent()

    result = agent.execute(state)

    print("\nDevice Analysis")
    print("=" * 60)

    print(json.dumps(result["device_result"], indent=4))


if __name__ == "__main__":
    main()