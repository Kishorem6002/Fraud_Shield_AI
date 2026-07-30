# FinGuard AI — Application Metadata Model

from typing import List, Optional
from pydantic import BaseModel, Field


class AppMetadata(BaseModel):
    """
    Core application metadata collected by a DataProvider.

    Populated by either ADBDataProvider (live device) or JSONDataProvider
    (demo data). All downstream tools consume this model exclusively.
    """

    # Identity
    app_name: str = Field(..., description="Application display name")
    package_name: str = Field(..., description="Android package identifier e.g. com.example.app")
    version_name: Optional[str] = Field(None, description="Version string shown to users e.g. 1.2.3")
    version_code: Optional[int] = Field(None, description="Internal monotonic version integer")

    # SDK
    min_sdk: Optional[int] = Field(None, description="Minimum Android SDK version required")
    target_sdk: Optional[int] = Field(None, description="Target Android SDK version")

    # Permissions
    permissions: List[str] = Field(default_factory=list, description="All declared permissions")

    # Distribution
    install_source: Optional[str] = Field(None, description="Install origin: play_store | sideload | unknown")
    apk_path: Optional[str] = Field(None, description="On-device path to the APK file")

    # Developer
    developer_name: Optional[str] = Field(None, description="Publisher or developer display name")
    developer_email: Optional[str] = Field(None, description="Developer contact email address")
    developer_website: Optional[str] = Field(None, description="Developer website URL")

    # Certificate
    certificate_issuer: Optional[str] = Field(None, description="Certificate issuer Distinguished Name")
    certificate_subject: Optional[str] = Field(None, description="Certificate subject Distinguished Name")
    certificate_fingerprint: Optional[str] = Field(None, description="SHA-256 fingerprint of signing certificate")
    certificate_serial: Optional[str] = Field(None, description="Certificate serial number")
    certificate_valid_from: Optional[str] = Field(None, description="Certificate validity start date ISO-8601")
    certificate_valid_until: Optional[str] = Field(None, description="Certificate validity end date ISO-8601")
    signature_algorithm: Optional[str] = Field(None, description="Signing algorithm e.g. SHA256withRSA")

    # ADB-sourced device fields
    is_debuggable: bool = Field(False, description="True if the APK has debuggable=true flag")
    is_test_only: bool = Field(False, description="True if the APK has testOnly=true flag")
    first_install_time: Optional[str] = Field(None, description="First install timestamp from device")
    last_update_time: Optional[str] = Field(None, description="Last update timestamp from device")
    exported_activities: List[str] = Field(default_factory=list, description="Exported activity class names")
    exported_services: List[str] = Field(default_factory=list, description="Exported service class names")
    broadcast_receivers: List[str] = Field(default_factory=list, description="Broadcast receiver class names")
    content_providers: List[str] = Field(default_factory=list, description="Content provider class names")
    shared_user_id: Optional[str] = Field(None, description="sharedUserId if declared")
    apk_signing_version: Optional[int] = Field(None, description="APK signing scheme version (1/2/3/4)")

    # Reputation signals
    play_store_rating: Optional[float] = Field(None, description="Play Store rating 0.0–5.0")
    play_store_reviews: Optional[int] = Field(None, description="Number of Play Store reviews")
    play_store_installs: Optional[str] = Field(None, description="Install count band e.g. 1,000,000+")
    play_store_last_updated: Optional[str] = Field(None, description="Last update date ISO-8601")
    play_store_url: Optional[str] = Field(None, description="Full Play Store listing URL")
