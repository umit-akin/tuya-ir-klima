"""Tek adımlı kurulum; ayarlar kartın menülerinden yapılır."""

from homeassistant.config_entries import ConfigFlow

from .ayar import varsayilan
from .const import DOMAIN


class TuyaIrKlimaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Kurulum akışı."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Onay ister ve kaydı oluşturur."""
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Tuya IR Klima", data={}, options=varsayilan())
