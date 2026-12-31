"""Qt application. Importing it prepares Windows to load Qt."""

from ucatch.core.windows_dll import prefer_system_icu

prefer_system_icu()
