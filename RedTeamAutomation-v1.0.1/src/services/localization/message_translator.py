"""
Message translation service for handling Traditional Chinese translations.
"""
from typing import Dict, Any, Optional
import re


class MessageTranslator:
    """
    Service for translating messages and handling string interpolation.
    """
    
    def __init__(self):
        """Initialize the message translator."""
        self.translations: Dict[str, Dict[str, Any]] = {}
    
    def load_translations(self, locale: str, translations: Dict[str, Any]) -> None:
        """
        Load translations for a specific locale.
        
        Args:
            locale: Locale code (e.g., 'zh-TW')
            translations: Translation dictionary
        """
        self.translations[locale] = translations
    
    def translate(self, key: str, locale: str = "zh-TW", **kwargs) -> str:
        """
        Translate a message key to the specified locale.
        
        Args:
            key: Translation key (dot-separated path, e.g., "api.responses.success")
            locale: Target locale
            **kwargs: Variables for string interpolation
            
        Returns:
            Translated message
        """
        if locale not in self.translations:
            return key  # Return key if locale not found
        
        # Navigate through nested dictionary using dot notation
        value = self.translations[locale]
        for part in key.split('.'):
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return key  # Return key if path not found
        
        if not isinstance(value, str):
            return key  # Return key if final value is not a string
        
        # Perform string interpolation
        return self._interpolate(value, **kwargs)
    
    def _interpolate(self, template: str, **kwargs) -> str:
        """
        Perform string interpolation on a template.
        
        Args:
            template: Template string with placeholders
            **kwargs: Variables for interpolation
            
        Returns:
            Interpolated string
        """
        # Handle {{variable}} style placeholders
        def replace_placeholder(match):
            var_name = match.group(1).strip()
            return str(kwargs.get(var_name, match.group(0)))
        
        result = re.sub(r'\{\{([^}]+)\}\}', replace_placeholder, template)
        
        # Handle {variable} style placeholders (Python format style)
        try:
            result = result.format(**kwargs)
        except (KeyError, ValueError):
            # If formatting fails, return the result as is
            pass
        
        return result
    
    def has_translation(self, key: str, locale: str = "zh-TW") -> bool:
        """
        Check if a translation exists for the given key and locale.
        
        Args:
            key: Translation key
            locale: Target locale
            
        Returns:
            True if translation exists, False otherwise
        """
        if locale not in self.translations:
            return False
        
        value = self.translations[locale]
        for part in key.split('.'):
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return False
        
        return isinstance(value, str)
    
    def get_all_keys(self, locale: str = "zh-TW", prefix: str = "") -> list:
        """
        Get all translation keys for a locale.
        
        Args:
            locale: Target locale
            prefix: Key prefix to filter by
            
        Returns:
            List of translation keys
        """
        if locale not in self.translations:
            return []
        
        def extract_keys(obj, current_prefix=""):
            keys = []
            if isinstance(obj, dict):
                for key, value in obj.items():
                    full_key = f"{current_prefix}.{key}" if current_prefix else key
                    if isinstance(value, dict):
                        keys.extend(extract_keys(value, full_key))
                    else:
                        keys.append(full_key)
            return keys
        
        all_keys = extract_keys(self.translations[locale])
        
        if prefix:
            return [key for key in all_keys if key.startswith(prefix)]
        
        return all_keys
    
    def translate_dict(self, data: Dict[str, Any], 
                      key_mappings: Dict[str, str],
                      locale: str = "zh-TW") -> Dict[str, Any]:
        """
        Translate dictionary values based on key mappings.
        
        Args:
            data: Dictionary to translate
            key_mappings: Mapping of data keys to translation keys
            locale: Target locale
            
        Returns:
            Dictionary with translated values
        """
        result = data.copy()
        
        for data_key, translation_key in key_mappings.items():
            if data_key in result:
                original_value = result[data_key]
                if isinstance(original_value, str):
                    # Try to translate the value
                    full_key = f"{translation_key}.{original_value.lower()}"
                    if self.has_translation(full_key, locale):
                        result[f"{data_key}_localized"] = self.translate(full_key, locale)
                    else:
                        # Try direct translation
                        if self.has_translation(translation_key, locale):
                            result[f"{data_key}_localized"] = self.translate(
                                translation_key, locale, value=original_value
                            )
        
        return result
    
    def get_localized_enum_values(self, enum_key: str, 
                                 locale: str = "zh-TW") -> Dict[str, str]:
        """
        Get localized values for an enum-like structure.
        
        Args:
            enum_key: Base key for the enum (e.g., "exercise.status")
            locale: Target locale
            
        Returns:
            Dictionary mapping enum values to localized strings
        """
        if locale not in self.translations:
            return {}
        
        # Navigate to the enum section
        value = self.translations[locale]
        for part in enum_key.split('.'):
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return {}
        
        if isinstance(value, dict):
            return {k: v for k, v in value.items() if isinstance(v, str)}
        
        return {}
    
    def format_list(self, items: list, locale: str = "zh-TW") -> str:
        """
        Format a list of items according to locale conventions.
        
        Args:
            items: List of items to format
            locale: Target locale
            
        Returns:
            Formatted list string
        """
        if not items:
            return ""
        
        if len(items) == 1:
            return str(items[0])
        
        # For Traditional Chinese, use 、 as separator and 和 before last item
        if locale == "zh-TW":
            if len(items) == 2:
                return f"{items[0]}和{items[1]}"
            else:
                return "、".join(str(item) for item in items[:-1]) + f"和{items[-1]}"
        
        # Default English-style formatting
        return ", ".join(str(item) for item in items[:-1]) + f" and {items[-1]}"
    
    def pluralize(self, count: int, singular_key: str, 
                 plural_key: Optional[str] = None,
                 locale: str = "zh-TW") -> str:
        """
        Handle pluralization for different locales.
        
        Args:
            count: Number of items
            singular_key: Translation key for singular form
            plural_key: Translation key for plural form (optional)
            locale: Target locale
            
        Returns:
            Pluralized string
        """
        # Traditional Chinese doesn't have plural forms like English
        if locale == "zh-TW":
            return self.translate(singular_key, locale, count=count)
        
        # For other locales, use standard pluralization
        if count == 1:
            return self.translate(singular_key, locale, count=count)
        else:
            key = plural_key or singular_key
            return self.translate(key, locale, count=count)