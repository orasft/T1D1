"""Russian additions for TrebleApp from the reference LineageOS 21 GSI."""
from pathlib import Path
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
STRINGS = ROOT / 'minimal/treble/res/values-ru/strings.xml'
MISSING = set("""
    app_name title_activity_top_level desc_activity_top_level title_activity_settings
    remove_root remove_telephony_subsystem error_dialog_title warning_dialog_title
    continue_question title_activity_updater checking_update_title update_found_title
    update_found_button update_not_found_title update_not_found_button
    downloading_update_title preparing_update_title applying_update_title
    applied_update_title success_install_message dynamic_device_message
    magisk_exists_message prevent_exit_message failed_download_message
    failed_install_message update_error_message menu_delete_ota delete_ota_message
""".split())


class TrebleRussianTests(unittest.TestCase):
    def test_reference_resources(self):
        tree = ElementTree.parse(STRINGS).getroot()
        self.assertEqual(tree.tag, 'resources')
        strings = {}
        for element in tree:
            self.assertEqual(element.tag, 'string')
            name = element.attrib['name']
            self.assertNotIn(name, strings)
            strings[name] = element.text
            if name != 'app_name':
                self.assertRegex(element.text, '[А-Яа-яЁё]', name)
                self.assertNotIn('%', element.text, name)
        self.assertEqual(strings.keys(), MISSING)
        self.assertEqual(strings['app_name'], 'TrebleDroidApp')
        self.assertEqual(strings['title_activity_top_level'], 'Настройки TrebleDroid')
        self.assertEqual(strings['desc_activity_top_level'], 'Настройки устройства')
        self.assertEqual(strings['delete_ota_message'].count(r'\n'), 2)
