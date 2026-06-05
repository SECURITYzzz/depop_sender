from concurrent.futures.thread import ThreadPoolExecutor
from queue import Queue
from threading import Event

import requests
from loguru import logger
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.webdriver import WebDriver

from depop_sender import DepopSender


class AdsPower:
    def __init__(self) -> None:
        self.api_key = ''
        self.profiles_num = 0
        self.stop_event = Event()

    def get_profiles(self) -> tuple[list[dict] | None, str | None]:
        if not self.api_key:
            error = 'AdsPower API token is not set.'
            logger.error(error)
            return None, error

        url = 'http://local.adspower.net:50325/api/v1/user/list'

        headers = {
            'Authorization': f'Bearer {self.api_key}'
        }

        page = 1
        profiles_pages = []
        while True:
            params = {
                'page_size': 100,
                'page': page
            }

            try:
                response = requests.get(url, headers=headers, params=params, timeout=10)
                if response.status_code == 200:
                    if response.json()['code'] != 0:
                        error = 'Operation failed'
                    else:
                        profiles_page = response.json()['data']['list']
                        profiles_pages += profiles_page
                        error = None

                        if len(profiles_page) < 100:
                            self.profiles_num = len(profiles_pages)
                            return profiles_pages, error
                        else:
                            page += 1
                            continue

                elif response.status_code == 401:
                    error = 'API token is expired or invalid.'

                else:
                    error = f"Status code: {response.status_code}"

                if error:
                    logger.error(error)
                    return profiles_pages, error

            except Exception as e:
                logger.error(f"Failed to fetch profiles from AdsPower API | {e}")
                return None, str(e)

    def update_api_key(self, api_key: str) -> None:
        self.api_key = api_key

    def configure_driver(self, profile_id: str) -> WebDriver:
        open_url = "http://local.adspower.net:50325/api/v1/browser/start?user_id=" + profile_id
        resp = requests.get(open_url, timeout=10).json()
        if resp["code"] != 0:
            msg = resp.get('msg', 'unknown error')
            logger.error(f"Failed to start browser profile | profile_id={profile_id} | {msg}")
            raise RuntimeError(f"AdsPower failed to start profile {profile_id}: {msg}")

        firefox_driver = resp["data"]["webdriver"]
        port = resp["data"]["marionette_port"]

        firefox_services = Service(executable_path=firefox_driver,
                                   service_args=['--marionette-port', port, '--connect-existing'])
        driver = webdriver.Firefox(service=firefox_services)
        return driver

    def run_profiles(self,
                     messages: list[str],
                     accounts_queue: Queue,
                     ads_queue: Queue,
                     profiles: dict,
                     accounts_num: int,
                     username: str) -> None:
        self.stop_event.clear()
        with ThreadPoolExecutor(max_workers=self.profiles_num) as executor:
            for profile_id, status in profiles.items():
                if self.stop_event.is_set():
                    logger.info("Stop requested, skipping remaining profiles")
                    break
                if status:
                    accounts = [accounts_queue.get() for _ in range(accounts_num)]
                    executor.submit(self.run_profile, profile_id, accounts, ads_queue, messages, username)

    def request_stop(self) -> None:
        self.stop_event.set()

    def run_profile(self, profile_id: str, accounts: list[str], ads_queue: Queue, messages: list[str], username: str) -> None:
        driver = self.configure_driver(profile_id=profile_id)
        ds = DepopSender(driver, stop_event=self.stop_event)
        for account in accounts:
            if self.stop_event.is_set():
                logger.info(f"Stop requested, aborting profile | profile_id={profile_id}")
                break
            ds.depop_sender_loop(account=account, ads_queue=ads_queue, messages=messages, username=username)
