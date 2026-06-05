import json
import time
from queue import Queue
from threading import Event

from loguru import logger
from selenium.common import (
    TimeoutException,
    NoSuchElementException,
    InvalidCookieDomainException,
)
from selenium.webdriver import ActionChains, Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.webdriver import WebDriver
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class DepopSender:
    def __init__(self, driver: WebDriver, stop_event: Event | None = None) -> None:
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
        self.actions = ActionChains(driver)
        self.main_window = driver.current_window_handle
        self.stop_event = stop_event

    def _stopped(self) -> bool:
        return self.stop_event is not None and self.stop_event.is_set()

    def depop_sender_loop(self, account: str, ads_queue: Queue, messages: list[str], username: str) -> None:
        if self._stopped():
            return
        self._add_cookies(account)
        if username:
            self._settings(username)
        for i in range(3):
            if self._stopped():
                logger.info("Stop requested, aborting account loop")
                break
            ad = ads_queue.get()
            self._ad_loop(ad_url=ad, message=messages[i])
        self.driver.delete_all_cookies()

    def _add_cookies(self, account: str) -> None:
        try:
            self.driver.get('https://www.depop.com/')
            main_window = self.driver.current_window_handle
            self._delete_side_windows(main_window)
            self.driver.delete_all_cookies()
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, 'body')))

            json_strings = account[1:-1].split('},')
            json_strings = [s.strip('{}') for s in json_strings]
            json_strings = [f'{{{s}}}' for s in json_strings]

            for json_string in json_strings:
                try:
                    cookie = json.loads(json_string)
                    self.driver.add_cookie(cookie)
                except InvalidCookieDomainException:
                    continue

            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, 'body')))
            self.driver.refresh()
        except Exception as e:
            logger.error(f"Failed to add cookies | account={account[:30]}... | {e}")

    def _settings(self, username: str) -> None:
        self.driver.get('https://www.depop.com/settings/')

        username_list = username.split(' ')
        first_name = username_list[0]
        if len(username_list) == 2:
            last_name = username_list[1]
        else:
            last_name = None

        first_name_input = self.wait.until(EC.presence_of_element_located((By.ID, 'firstName__input')))
        first_name_input.clear()
        first_name_input.send_keys(first_name)

        if last_name:
            last_name_input = self.wait.until(EC.presence_of_element_located((By.ID, 'lastName__input')))
            last_name_input.clear()
            last_name_input.send_keys(last_name)

        save_btn = self.wait.until(EC.presence_of_element_located((By.CLASS_NAME, 'eiIIwx')))
        self.driver.execute_script("arguments[0].scrollIntoView();", save_btn)
        time.sleep(3)
        self.actions.move_to_element(save_btn).click(save_btn).perform()

    def _ad_loop(self, ad_url: str, message: str) -> None:
        self.driver.get(ad_url)

        # Parse only the fields whose placeholders appear in the message template
        if '{title}' in message:
            message = message.replace('{title}', self._find_title())
        if '{price}' in message:
            message = message.replace('{price}', self._find_price())
        if '{photo}' in message:
            message = message.replace('{photo}', self._find_photo())

        try:
            buttons = self.driver.find_elements(By.CLASS_NAME, 'SecondaryButton-sc-8ad9f5dd-0')
            if len(buttons) < 2:
                logger.warning(f"Dialog button not found | ad_url={ad_url}")
                return
            dialog_btn = buttons[1]
        except NoSuchElementException:
            logger.warning(f"Dialog button not found | ad_url={ad_url}")
            return

        dialog_url = dialog_btn.get_attribute('href')
        self.driver.get(dialog_url)
        self._send_message(message=message)

    def _send_message(self, message: str) -> None:
        textarea_locator = (By.CLASS_NAME, 'MessageComposer-styles__MessageComposerField-sc-f860d5b0-0')
        max_retries = 5
        for attempt in range(max_retries):
            try:
                textarea = self.wait.until(EC.presence_of_element_located(textarea_locator))
                break
            except TimeoutException:
                logger.warning(f"Message textarea not found, retrying | attempt={attempt + 1}/{max_retries}")
                self.driver.refresh()
        else:
            logger.error(f"Failed to find message textarea after {max_retries} attempts")
            return

        textarea.send_keys(message)
        time.sleep(2)
        self.actions.click(textarea).key_down(Keys.ENTER).key_up(Keys.ENTER).perform()
        time.sleep(5)
        self.actions.click(textarea).send_keys(Keys.ENTER).perform()
        time.sleep(5)

    def _find_price(self) -> str:
        try:
            element = self.driver.find_element(By.CLASS_NAME, 'Price-styles__FullPrice-sc-f7c1dfcc-0')
            return element.text
        except NoSuchElementException:
            logger.debug("Price element not found, using fallback")
            return 'price'

    def _find_photo(self) -> str:
        try:
            photo_element = self.driver.find_element(By.CLASS_NAME, 'dEeFvp')
            return photo_element.get_attribute('src')
        except NoSuchElementException:
            logger.debug("Photo element not found, using fallback")
            return 'photo_url'

    def _find_title(self) -> str:
        try:
            title_element = self.driver.find_element(
                By.CLASS_NAME, 'ProductDetailsSticky-styles__ProductTitle-sc-acdd0d1d-1'
            )
            return title_element.text
        except NoSuchElementException:
            logger.debug("Title element not found, using fallback")
            return 'title'

    def _delete_side_windows(self, main_window: str) -> None:
        for handle in self.driver.window_handles:
            if handle != main_window:
                self.driver.switch_to.window(handle)
                self.driver.close()
        self.driver.switch_to.window(main_window)
