#!/usr/bin/env python3

import argparse
import os
import subprocess
import sys
import time

import requests

# -----------------------------------------------
# FUNCTIONS
# -----------------------------------------------


def check_driver():
    """
    Check NVMe drive health using smartctl.

    Runs smartctl to display detailed drive information for /dev/nvme0n1.
    Requires sudo privileges.
    """
    try:
        subprocess.run(["sudo", "smartctl", "-a", "/dev/nvme0n1"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Command failed with error: {e}", file=sys.stderr)


def fkill(signal=9):
    """
    Interactive process killer using fzf for selection.

    Parameters
    ----------
    signal : int, optional
        Signal number to send to the process, by default 9 (SIGKILL)
    """
    try:
        uid = os.getuid()
        ps_command = f"ps -f -u {uid} | sed 1d" if uid != 0 else "ps -ef | sed 1d"

        # Use fzf to filter the process list and awk to get the PID(s)
        result = subprocess.run(
            f"{ps_command} | fzf -m | awk '{{print $2}}'",
            shell=True,
            capture_output=True,
            text=True,
        )

        pids = result.stdout.strip().splitlines()

        if pids:
            subprocess.run(["kill", f"-{signal}"] + pids, check=True)
        else:
            print("No process selected.")

    except subprocess.CalledProcessError as e:
        print(f"Command failed with error: {e}", file=sys.stderr)


def weather(location="Serangoon", detailed=False, multi_city=False):
    """
    Get weather information from wttr.in

    Args:
        location: City name for weather (default: "Serangoon")
        detailed: Show detailed weather with multiple formats
        multi_city: Show weather for multiple major cities
    """
    try:
        if multi_city:
            # Show multiple cities with format 3
            cities = ["London", "Athens", "Singapore", "Shanghai"]
            for city in cities:
                url = f"https://wttr.in/{city}?format=3"
                response = requests.get(url)
                if response.status_code == 200:
                    print(response.text.strip())
        elif detailed:
            # Show multiple formats for the location
            formats = [1, 2, 3, 4]
            for fmt in formats:
                url = f"https://wttr.in/{location}?format={fmt}"
                response = requests.get(url)
                if response.status_code == 200:
                    print(response.text.strip())

            # Also show the full detailed view
            url = f"https://wttr.in/{location}"
            response = requests.get(url)
            if response.status_code == 200:
                print(response.text)
        else:
            # Simple format v2 view
            url = f"https://wttr.in/{location}?m2F&format=v2"
            response = requests.get(url)
            if response.status_code == 200:
                print(response.text)
            else:
                print(f"Failed to retrieve weather data: {response.status_code}")
    except requests.RequestException as e:
        print(f"An error occurred: {e}")


def ip_address(ip=""):
    try:
        url = f"https://ipinfo.io/{ip}"
        headers = {"Accept": "application/json"}
        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            data = response.json()
            # Remove 'loc', 'postal', and 'readme' fields
            for field in ["loc", "postal", "readme"]:
                data.pop(field, None)
            print(data)
        else:
            print(f"Failed to retrieve IP information: {response.status_code}")

    except requests.RequestException as e:
        print(f"An error occurred: {e}")


def hours_since_last_commit():
    """
    Calculate and display hours since the last git commit.

    Retrieves the timestamp of the last git commit and calculates
    how many hours have elapsed since then.
    """
    try:
        # Get the current time in seconds since the epoch
        now = int(time.time())

        # Get the last commit time in seconds since the epoch
        last_commit = subprocess.check_output(["git", "log", "--pretty=format:%at", "-1"], text=True).strip()

        # Calculate the difference in seconds
        seconds_since_last_commit = now - int(last_commit)

        # Convert seconds to hours
        hours_since_last_commit = seconds_since_last_commit // 3600

        print(f"Hours since last commit: {hours_since_last_commit}")

    except subprocess.CalledProcessError as e:
        print(f"An error occurred while running git command: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="Linux Utility", description="Utility CLI for Linux custom commands")
    parser.add_argument("-hlc", "--hours_since_last_commit", action="store_true")
    parser.add_argument("-with", "--weather", action="store_true")
    parser.add_argument("-wd", "--weather_detailed", action="store_true")
    parser.add_argument("-wc", "--weather_cities", action="store_true")

    args = parser.parse_args()
    if args.hours_since_last_commit:
        hours_since_last_commit()
    elif args.weather:
        weather()
    elif args.weather_detailed:
        weather(detailed=True)
    elif args.weather_cities:
        weather(multi_city=True)
