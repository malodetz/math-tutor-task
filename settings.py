""" App-wide settings. """
from typing import Union
from pydantic_settings import BaseSettings, SettingsConfigDict



class Settings(BaseSettings):
    """ Settings for the application. Most options are parsed from ENV or CLI arguments, with CLI taking priority. """
    model_config = SettingsConfigDict(cli_parse_args=True)

    # Main
    HOST: str = '0.0.0.0'
    PORT: int = 12000
    TITLE: str = 'Assistant'
    DARKMODE: bool = True

    TOKENIZER: Union[str, None] = 'Qwen/Qwen2.5-0.5B'

    # Tabs
    SHOW_TABS: bool = True
    SHOW_SETTINGS_TAB: bool = True
    SHOW_SETTINGS_JSON: bool = False
    SHOW_DIFFUSION_TAB: bool = True
    SHOW_APPEARANCE_TAB: bool = False

    # Auth
    ENABLE_AUTH: bool = False
    FORCED_USER_ID: Union[str, None] = None #'forced'

    # History of conversations

    # Enable feautures
    ENABLE_VOICE: bool = False
    ENABLE_FILE_UPLOAD: bool = False
    ENABLE_DOCUMENTS: bool = False

    ENABLE_LOCAL_STORAGE: bool = False

    # Database: users
    DB_USERS_NAME: str = 'mydatabase'
    DB_USERS_USER: str = 'postgres'
    DB_USERS_PASSWORD: str = 'button_mouse_postgres'
    DB_USERS_HOST: str = '82.148.26.133'
    DB_USERS_PORT: int = 5432
    DB_USERS_VERBOSE: bool = False

    # Database: chats
    DB_CHATS_NAME: str = 'mydatabase'
    DB_CHATS_USER: str = 'postgres'
    DB_CHATS_PASSWORD: str = 'button_mouse_postgres'
    DB_CHATS_HOST: str = '82.148.26.133'
    DB_CHATS_PORT: int = 5432
    DB_CHATS_VERBOSE: bool = False


settings = Settings()
