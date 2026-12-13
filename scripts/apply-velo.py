#!/usr/bin/env python3
"""Apply Velo branding, de-bloating, and low-RAM defaults onto a brave-core checkout."""

from __future__ import annotations

import argparse
import shutil
import sys
import textwrap
import time
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent


def replace_once(
    file_path: Path,
    old: str,
    new: str,
    *,
    dry_run: bool = False,
    required: bool = True,
) -> bool:
    """Replace an exact substring if present; idempotent if already applied."""
    if not file_path.exists():
        msg = f"Missing expected file: {file_path}"
        if required:
            raise FileNotFoundError(msg)
        print(f"[warn] {msg}")
        return False

    content = file_path.read_text(encoding="utf-8")
    if new in content:
        print(f"[ok] Already applied in {file_path.name}")
        return False

    if old not in content:
        msg = f"Target snippet not found in {file_path}: {old!r}"
        if required:
            raise ValueError(msg)
        print(f"[warn] {msg}")
        return False

    updated = content.replace(old, new, 1)
    if dry_run:
        print(f"[dry-run] Would update {file_path}")
    else:
        file_path.write_text(updated, encoding="utf-8")
        print(f"[updated] {file_path}")
    return True


def _s(text: str, indent: int = 0) -> str:
    """Turn an indented snippet literal into the exact text to match.

    Snippet literals in VELO_ADBLOCK_PATCHES are written indented for
    readability. The shared indentation is removed and `indent` spaces are put
    in its place, so a snippet that lives inside a function passes the base
    indentation the file actually uses.
    """
    return textwrap.indent(textwrap.dedent(text).strip("\n"), " " * indent)


# Patches that keep ad blocking working without Brave's component servers.
#
# Each entry is (path relative to brave/, upstream snippet, Velo snippet).
# Velo builds carry no Brave services key, so go-updater.brave.com answers 403
# and Brave's filter-list components never install. The snippets are matched
# against unpatched Brave sources, so applying them is idempotent.
# Patches that keep ad blocking working without Brave's component servers.
#
# Each entry is (path relative to brave/, upstream snippet, Velo snippet).
# Velo builds carry no Brave services key, so go-updater.brave.com answers 403
# and Brave's filter-list components never install. The snippets are matched
# against unpatched Brave sources, so applying them is idempotent.
VELO_ADBLOCK_PATCHES = (
    (
        "components/brave_shields/core/browser/ad_block_component_service_manager.cc",
        _s(
            """\
            #include "brave/components/brave_shields/core/common/pref_names.h"
            #include "components/component_updater/component_updater_service.h"
            """
        ),
        _s(
            """\
            #include "brave/components/brave_shields/core/common/pref_names.h"
            #include "brave/components/constants/brave_services_key.h"
            #include "components/component_updater/component_updater_service.h"
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_component_service_manager.cc",
        _s(
            """\
            if (base::FeatureList::IsEnabled(features::kAdblockDATCache)) {
              default_gate_ = std::make_unique<ComponentProvidersGate>(
                  true, filters_provider_manager_);
              additional_gate_ = std::make_unique<ComponentProvidersGate>(
                  false, filters_provider_manager_);
            }
            """,
            2,
        ),
        _s(
            """\
            // Brave's component server rejects builds without a Brave services
            // key (Velo is one of them). In that case the catalog can never
            // load, so these gates would keep the adblock engine empty forever.
            // Skip them when no key is available.
            const bool component_updates_available =
                !std::string_view(BUILDFLAG(BRAVE_SERVICES_KEY)).empty();
            if (base::FeatureList::IsEnabled(features::kAdblockDATCache) &&
                component_updates_available) {
              default_gate_ = std::make_unique<ComponentProvidersGate>(
                  true, filters_provider_manager_);
              additional_gate_ = std::make_unique<ComponentProvidersGate>(
                  false, filters_provider_manager_);
            }
            """,
            2,
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_service.cc",
        _s(
            """\
            #include "base/memory/scoped_refptr.h"
            #include "base/sequence_checker.h"
            """
        ),
        _s(
            """\
            #include "base/memory/scoped_refptr.h"
            #include "base/path_service.h"
            #include "base/sequence_checker.h"
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_service.cc",
        _s(
            """\
            #include "base/trace_event/trace_event.h"
            #include "brave/components/brave_shields/core/browser/ad_block_component_filters_provider.h"
            """
        ),
        _s(
            """\
            #include "base/trace_event/trace_event.h"
            #include "base/values.h"
            #include "brave/components/brave_shields/core/browser/ad_block_component_filters_provider.h"
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_service.cc",
        _s(
            """\
            namespace brave_shields {

            AdBlockService::SourceProviderObserver::SourceProviderObserver(
            """
        ),
        _s(
            """\
            namespace brave_shields {

            namespace {

            // Public filter lists bundled with Velo (see resources/filter-lists). They are
            // seeded into the adblock engine on first run so ads are blocked before the
            // first page finishes loading, without relying on Brave's component updater
            // (which rejects builds that lack a Brave services key).
            constexpr struct {
              const char* url;
              const char* title;
              const char* homepage;
              const char* bundled_file;
            } kDefaultFilterLists[] = {
                {"https://easylist.to/easylist/easylist.txt", "EasyList",
                 "https://easylist.to/", "easylist.txt"},
                {"https://easylist.to/easylist/easyprivacy.txt", "EasyPrivacy",
                 "https://easylist.to/", "easyprivacy.txt"},
                {"https://raw.githubusercontent.com/brave/adblock-lists/master/"
                 "brave-unbreak.txt",
                 "Brave Unbreak", "https://github.com/brave/adblock-lists",
                 "brave-unbreak.txt"},
                {"https://raw.githubusercontent.com/uBlockOrigin/uAssets/master/filters/"
                 "filters.txt",
                 "uBlock filters", "https://github.com/uBlockOrigin/uAssets",
                 "ublock-filters.txt"},
            };

            }  // namespace

            bool GetBundledFilterListPath(const std::string& url, base::FilePath* path) {
              for (const auto& list : kDefaultFilterLists) {
                if (url != list.url) {
                  continue;
                }
                base::FilePath assets_dir;
                if (!base::PathService::Get(base::DIR_ASSETS, &assets_dir)) {
                  return false;
                }
                *path = assets_dir.AppendASCII("velo-filter-lists")
                            .AppendASCII(list.bundled_file);
                return true;
              }
              return false;
            }

            AdBlockService::SourceProviderObserver::SourceProviderObserver(
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_service.cc",
        _s(
            """\
            registry->RegisterDictionaryPref(prefs::kAdBlockRegionalFilters);
            registry->RegisterDictionaryPref(prefs::kAdBlockListSubscriptions);
            registry->RegisterBooleanPref(prefs::kAdBlockCheckedDefaultRegion, false);
            """,
            2,
        ),
        _s(
            """\
            registry->RegisterDictionaryPref(prefs::kAdBlockRegionalFilters);

            // Velo builds do not carry Brave's services key, so the component updater
            // cannot download Brave's filter-list catalog. Seed a few public lists as
            // ordinary subscriptions so that ad blocking works out of the box; they are
            // fetched once and refreshed like any other subscription.
            base::DictValue default_subscriptions;
            for (const auto& list : kDefaultFilterLists) {
              base::DictValue entry;
              entry.Set("enabled", true);
              entry.Set("title", list.title);
              entry.Set("homepage", list.homepage);
              default_subscriptions.Set(list.url, std::move(entry));
            }
            registry->RegisterDictionaryPref(prefs::kAdBlockListSubscriptions,
                                             std::move(default_subscriptions));
            registry->RegisterBooleanPref(prefs::kAdBlockCheckedDefaultRegion, false);
            """,
            2,
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_service.h",
        _s(
            """\
            // Registers the local_state preferences used by Adblock
            void RegisterPrefsForAdBlockService(PrefRegistrySimple* registry);
            """
        ),
        _s(
            """\
            // Returns the on-disk location of the copy of a default filter list that
            // ships with the browser, for `url`. Returns false when `url` is not one of
            // the bundled lists or the location is unknown.
            bool GetBundledFilterListPath(const std::string& url, base::FilePath* path);

            // Registers the local_state preferences used by Adblock
            void RegisterPrefsForAdBlockService(PrefRegistrySimple* registry);
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_subscription_service_manager.cc",
        _s(
            """\
            #include "base/json/values_util.h"
            #include "base/task/thread_pool.h"
            """
        ),
        _s(
            """\
            #include "base/json/values_util.h"
            #include "base/logging.h"
            #include "base/task/thread_pool.h"
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_subscription_service_manager.cc",
        _s(
            """\
            #include "brave/components/brave_shields/core/browser/ad_block_list_p3a.h"
            #include "brave/components/brave_shields/core/browser/ad_block_subscription_filters_provider.h"
            """
        ),
        _s(
            """\
            #include "brave/components/brave_shields/core/browser/ad_block_list_p3a.h"
            #include "brave/components/brave_shields/core/browser/ad_block_service.h"
            #include "brave/components/brave_shields/core/browser/ad_block_subscription_filters_provider.h"
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_subscription_service_manager.cc",
        _s(
            """\
            const base::FilePath::CharType kSubscriptionsDir[] =
                FILE_PATH_LITERAL("FilterListSubscriptionCache");

            }  // namespace
            """
        ),
        _s(
            """\
            const base::FilePath::CharType kSubscriptionsDir[] =
                FILE_PATH_LITERAL("FilterListSubscriptionCache");

            // Velo ships a copy of its default filter lists next to the binary so that
            // ad blocking is active for the very first page load, before any download has
            // had a chance to run. Copy it into the profile cache when nothing is cached
            // yet; later loads use the cached (and periodically refreshed) copy.
            void SeedBundledFilterList(const GURL& sub_url,
                                       const base::FilePath& list_path) {
              if (base::PathExists(list_path)) {
                return;
              }

              base::FilePath bundled_path;
              if (!GetBundledFilterListPath(sub_url.spec(), &bundled_path) ||
                  !base::PathExists(bundled_path)) {
                return;
              }

              if (!base::CreateDirectory(list_path.DirName()) ||
                  !base::CopyFile(bundled_path, list_path)) {
                LOG(WARNING) << "Could not seed bundled filter list: " << sub_url;
                base::DeleteFile(list_path);
              }
            }

            }  // namespace
            """
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_subscription_service_manager.cc",
        _s(
            """\
            if (info.enabled) {
              auto subscription_filters_provider =
                  std::make_unique<AdBlockSubscriptionFiltersProvider>(
                      filters_provider_manager_,
                      GetSubscriptionPath(sub_url).Append(
                          kCustomSubscriptionListText),
                      base::BindRepeating(
                          &AdBlockSubscriptionServiceManager::OnListMetadata,
                          weak_ptr_factory_.GetWeakPtr(), sub_url));
            """,
            6,
        ),
        _s(
            """\
            if (info.enabled) {
              base::FilePath list_path =
                  GetSubscriptionPath(sub_url).Append(kCustomSubscriptionListText);
              SeedBundledFilterList(sub_url, list_path);

              auto subscription_filters_provider =
                  std::make_unique<AdBlockSubscriptionFiltersProvider>(
                      filters_provider_manager_,
                      list_path,
                      base::BindRepeating(
                          &AdBlockSubscriptionServiceManager::OnListMetadata,
                          weak_ptr_factory_.GetWeakPtr(), sub_url));
            """,
            6,
        ),
    ),
    (
        "components/brave_shields/core/browser/ad_block_subscription_service_manager.cc",
        _s(
            """\
            constexpr base::TimeDelta kListCheckInitialDelay = base::Minutes(1);
            """
        ),
        _s(
            """\
            // Velo seeds default subscriptions, so fetch them shortly after startup
            // instead of waiting a full minute before the first page loads.
            constexpr base::TimeDelta kListCheckInitialDelay = base::Seconds(3);
            """
        ),
    ),
)


def apply_velo(brave_dir: Path, *, dry_run: bool = False) -> None:
    if not brave_dir.is_dir():
        raise FileNotFoundError(
            f"brave-core directory not found at {brave_dir}. Run ./scripts/init.sh first."
        )

    # 1. Replace BRANDING file and app icons
    src_branding = ROOT_DIR / "branding" / "BRANDING"
    theme_dir = brave_dir / "app" / "theme" / "brave"
    dst_branding = theme_dir / "BRANDING"
    if not theme_dir.is_dir():
        raise FileNotFoundError(f"Missing Brave theme directory: {theme_dir}")
    if dry_run:
        print(f"[dry-run] Would copy {src_branding} -> {dst_branding}")
    else:
        shutil.copy2(src_branding, dst_branding)
        print(f"[updated] {dst_branding}")

    src_icons_dir = ROOT_DIR / "branding" / "icons"
    if src_icons_dir.is_dir():
        icon_files = {
            p.name: p for p in src_icons_dir.glob("product_logo_*.png")
        }
        target_dirs = [
            theme_dir,
            theme_dir / "linux",
            brave_dir / "app" / "theme" / "default_100_percent" / "brave",
            brave_dir / "app" / "theme" / "default_200_percent" / "brave",
        ]
        for tdir in target_dirs:
            if not tdir.is_dir():
                continue
            for name, src_icon in sorted(icon_files.items()):
                dst_icon = tdir / name
                if dst_icon.exists() or tdir == theme_dir / "linux":
                    if dry_run:
                        print(f"[dry-run] Would copy {src_icon} -> {dst_icon}")
                    else:
                        shutil.copy2(src_icon, dst_icon)
                        print(f"[updated] {dst_icon}")
        dev_logo = theme_dir / "linux" / "product_logo_128_development.png"
        src_128 = icon_files.get("product_logo_128.png")
        if src_128 and dev_logo.exists():
            if dry_run:
                print(f"[dry-run] Would copy {src_128} -> {dev_logo}")
            else:
                shutil.copy2(src_128, dev_logo)
                print(f"[updated] {dev_logo}")

    # 2. Update build/config.gni product & package names
    config_gni = brave_dir / "build" / "config.gni"
    replace_once(
        config_gni,
        '  brave_product_name = "brave"',
        '  brave_product_name = "velo"',
        dry_run=dry_run,
    )
    replace_once(
        config_gni,
        '  brave_dist_name = "brave"\n  brave_linux_package_name = "brave-browser"',
        '  brave_dist_name = "velo"\n  brave_linux_package_name = "velo-browser"',
        dry_run=dry_run,
    )

    # 3. Update Linux output binary names in build/linux/BUILD.gn
    linux_build_gn = brave_dir / "build" / "linux" / "BUILD.gn"
    replace_once(
        linux_build_gn,
        'outputs = [ "$root_out_dir/brave" ]',
        'outputs = [ "$root_out_dir/velo" ]',
        dry_run=dry_run,
    )
    replace_once(
        linux_build_gn,
        'outputs = [ "$root_out_dir/brave_sandbox" ]',
        'outputs = [ "$root_out_dir/velo_sandbox" ]',
        dry_run=dry_run,
    )

    app_linux_build_gn = brave_dir / "app" / "linux" / "BUILD.gn"
    replace_once(
        app_linux_build_gn,
        '  binary = "$brave_dist_dir/brave"',
        '  binary = "$brave_dist_dir/$brave_product_name"',
        dry_run=dry_run,
        required=False,
    )

    installer_sources_gni = brave_dir / "installer" / "linux" / "sources.gni"
    replace_once(
        installer_sources_gni,
        '  "$root_out_dir/brave",\n  "$root_out_dir/brave_sandbox",',
        '  "$root_out_dir/velo",\n  "$root_out_dir/velo_sandbox",',
        dry_run=dry_run,
        required=False,
    )

    chrome_installer_gn = (
        brave_dir.parent / "chrome" / "installer" / "linux" / "BUILD.gn"
    )
    replace_once(
        chrome_installer_gn,
        '  binary_input = "$root_out_dir/brave"\n',
        '  binary_input = "$root_out_dir/velo"\n',
        dry_run=dry_run,
        required=False,
    )
    replace_once(
        chrome_installer_gn,
        '  binary_input = "$root_out_dir/brave_sandbox"\n',
        '  binary_input = "$root_out_dir/velo_sandbox"\n',
        dry_run=dry_run,
        required=False,
    )

    # 4. Separate Linux user profile directory (~/.config/Velo/Velo-Browser)
    paths_linux = (
        brave_dir / "chromium_src" / "chrome" / "common" / "chrome_paths_linux.cc"
    )
    replace_once(
        paths_linux,
        '"BraveSoftware/Brave-Browser" + data_dir_suffix',
        '"Velo/Velo-Browser" + data_dir_suffix',
        dry_run=dry_run,
    )

    # 5. Disable P3A and stats reporting defaults
    p3a_service = brave_dir / "components" / "p3a" / "p3a_service.cc"
    replace_once(
        p3a_service,
        "  registry->RegisterBooleanPref(kP3AEnabled,\n"
        "                                !BUILDFLAG(IS_BRAVE_ORIGIN_BRANDED));",
        "  registry->RegisterBooleanPref(kP3AEnabled, false);",
        dry_run=dry_run,
        required=False,
    )

    local_prefs = brave_dir / "browser" / "brave_local_state_prefs.cc"
    replace_once(
        local_prefs,
        "registry->RegisterBooleanPref(kStatsReportingEnabled, true);",
        "registry->RegisterBooleanPref(kStatsReportingEnabled, false);",
        dry_run=dry_run,
        required=False,
    )

    # 6. Trim New Tab stats widget default to reduce NTP overhead
    profile_prefs = brave_dir / "browser" / "brave_profile_prefs.cc"
    replace_once(
        profile_prefs,
        "registry->RegisterBooleanPref(kNewTabPageShowStats, true);",
        "registry->RegisterBooleanPref(kNewTabPageShowStats, false);",
        dry_run=dry_run,
        required=False,
    )

    # 7. Guard unguarded containers mojom dep in browser/ui/BUILD.gn when enable_containers=false
    ui_build_gn = brave_dir / "browser" / "ui" / "BUILD.gn"
    replace_once(
        ui_build_gn,
        '      "//brave/components/containers/buildflags",\n'
        '      "//brave/components/containers/core/mojom",\n'
        '      "//brave/components/playlist/core/common/buildflags",\n'
        '      "//brave/components/psst/buildflags",\n'
        '      "//brave/components/text_recognition/common/buildflags",\n'
        '      "//brave/components/tor/buildflags",\n'
        '      "//chrome/browser/ui/side_panel",\n'
        '      "//chrome/browser/ui/tabs",\n'
        '      "//chrome/browser/ui/tabs:tab_model",\n'
        '      "//content/public/browser",\n'
        '      "//ui/base",\n'
        '      "//ui/events:events_base",\n'
        '      "//url",\n'
        '    ]',
        '      "//brave/components/containers/buildflags",\n'
        '      "//brave/components/playlist/core/common/buildflags",\n'
        '      "//brave/components/psst/buildflags",\n'
        '      "//brave/components/text_recognition/common/buildflags",\n'
        '      "//brave/components/tor/buildflags",\n'
        '      "//chrome/browser/ui/side_panel",\n'
        '      "//chrome/browser/ui/tabs",\n'
        '      "//chrome/browser/ui/tabs:tab_model",\n'
        '      "//content/public/browser",\n'
        '      "//ui/base",\n'
        '      "//ui/events:events_base",\n'
        '      "//url",\n'
        '    ]\n'
        '    if (enable_containers) {\n'
        '      public_deps += [ "//brave/components/containers/core/mojom" ]\n'
        '    }',
        dry_run=dry_run,
        required=False,
    )

    commander_build_gn = brave_dir / "browser" / "ui" / "commander" / "BUILD.gn"
    replace_once(
        commander_build_gn,
        'import("//brave/components/commander/common/buildflags/buildflags.gni")\n',
        'import("//brave/components/commander/common/buildflags/buildflags.gni")\n'
        'import("//brave/components/containers/buildflags/buildflags.gni")\n',
        dry_run=dry_run,
        required=False,
    )
    replace_once(
        commander_build_gn,
        '    "//brave/components/commander/browser",\n'
        '    "//brave/components/containers/core/common:features",\n'
        '    "//brave/components/resources:strings_grit",',
        '    "//brave/components/commander/browser",\n'
        '    "//brave/components/resources:strings_grit",',
        dry_run=dry_run,
        required=False,
    )
    replace_once(
        commander_build_gn,
        '    "//testing/gmock",\n'
        '    "//testing/gtest",\n'
        '  ]\n'
        '}\n\n'
        'source_set("interactive_ui_tests")',
        '    "//testing/gmock",\n'
        '    "//testing/gtest",\n'
        '  ]\n'
        '  if (enable_containers) {\n'
        '    deps += [ "//brave/components/containers/core/common:features" ]\n'
        '  }\n'
        '}\n\n'
        'source_set("interactive_ui_tests")',
        dry_run=dry_run,
        required=False,
    )

    # 8. Ensure LASTCHANGE.committime is positive so build_timestamp is not negative
    lastchange_time = brave_dir.parent / "build" / "util" / "LASTCHANGE.committime"
    if lastchange_time.exists():
        raw_ts = lastchange_time.read_text(encoding="utf-8").strip()
        if raw_ts.isdigit() and int(raw_ts) <= 0:
            if dry_run:
                print(f"[dry-run] Would set positive timestamp in {lastchange_time}")
            else:
                lastchange_time.write_text(str(int(time.time())), encoding="utf-8")
                print(f"[updated] {lastchange_time}")

    # 9. Guard unguarded container_model.h include in brave_tab.cc when enable_containers=false
    brave_tab_cc = (
        brave_dir / "browser" / "ui" / "views" / "tabs" / "brave_tab.cc"
    )
    replace_once(
        brave_tab_cc,
        '#include "brave/browser/ui/containers/container_model.h"\n'
        '#include "brave/browser/ui/tabs/brave_tab_prefs.h"',
        '#if BUILDFLAG(ENABLE_CONTAINERS)\n'
        '#include "brave/browser/ui/containers/container_model.h"\n'
        '#endif  // BUILDFLAG(ENABLE_CONTAINERS)\n'
        '#include "brave/browser/ui/tabs/brave_tab_prefs.h"',
        dry_run=dry_run,
        required=False,
    )

    # 10. Guard unused GetStoragePartitionConfigToInherit in browser_navigator.cc
    browser_navigator_cc = (
        brave_dir
        / "chromium_src"
        / "chrome"
        / "browser"
        / "ui"
        / "navigator"
        / "browser_navigator.cc"
    )
    replace_once(
        browser_navigator_cc,
        "std::optional<content::StoragePartitionConfig>\n"
        "GetStoragePartitionConfigToInherit(const NavigateParams& params) {\n"
        "#if BUILDFLAG(ENABLE_CONTAINERS)\n"
        "  if (auto config = containers::GetStoragePartitionConfigToInherit(params)) {\n"
        "    return config;\n"
        "  }\n"
        "#endif  // BUILDFLAG(ENABLE_CONTAINERS)\n"
        "  return std::nullopt;\n"
        "}",
        "#if BUILDFLAG(ENABLE_CONTAINERS)\n"
        "std::optional<content::StoragePartitionConfig>\n"
        "GetStoragePartitionConfigToInherit(const NavigateParams& params) {\n"
        "  if (auto config = containers::GetStoragePartitionConfigToInherit(params)) {\n"
        "    return config;\n"
        "  }\n"
        "  return std::nullopt;\n"
        "}\n"
        "#endif  // BUILDFLAG(ENABLE_CONTAINERS)",
        dry_run=dry_run,
        required=False,
    )

    # 11. Include base/values.h in pinned_tab_codec.cc when enable_containers=false
    pinned_tab_codec_cc = (
        brave_dir
        / "chromium_src"
        / "chrome"
        / "browser"
        / "ui"
        / "tabs"
        / "pinned_tab_codec.cc"
    )
    replace_once(
        pinned_tab_codec_cc,
        '#include "chrome/browser/ui/tabs/pinned_tab_codec.h"\n\n'
        '#include "brave/components/containers/buildflags/buildflags.h"',
        '#include "chrome/browser/ui/tabs/pinned_tab_codec.h"\n\n'
        '#include "base/values.h"\n'
        '#include "brave/components/containers/buildflags/buildflags.h"',
        dry_run=dry_run,
        required=False,
    )

    # 12. Guard container logic in tab_hover_card_bubble_view.cc when enable_containers=false
    tab_hover_cc = (
        brave_dir
        / "chromium_src"
        / "chrome"
        / "browser"
        / "ui"
        / "views"
        / "tabs"
        / "hovercard"
        / "tab_hover_card_bubble_view.cc"
    )
    replace_once(
        tab_hover_cc,
        '#include "ui/views/view_class_properties.h"\n\n'
        '#include <chrome/browser/ui/views/tabs/hovercard/tab_hover_card_bubble_view.cc>',
        '#include "brave/components/containers/buildflags/buildflags.h"\n'
        '#include "ui/views/view_class_properties.h"\n\n'
        '#include <chrome/browser/ui/views/tabs/hovercard/tab_hover_card_bubble_view.cc>',
        dry_run=dry_run,
        required=False,
    )
    replace_once(
        tab_hover_cc,
        '    auto container_card_data = anchor_target->GetContainerCardData();\n'
        '    if (!container_card_data) {\n'
        '      container_label_->SetVisible(false);\n'
        '      container_label_->SetImageModel(views::Button::STATE_NORMAL, {});\n'
        '      container_label_->SetText({});\n'
        '      container_label_->SetBackground(nullptr);\n'
        '      return;\n'
        '    }\n\n'
        '    container_label_->SetImageModel(views::Button::STATE_NORMAL,\n'
        '                                    container_card_data->container_icon);\n'
        '    container_label_->SetText(container_card_data->container_name);\n'
        '    container_label_->SetBackground(views::CreateRoundedRectBackground(\n'
        '        container_card_data->container_background_color,\n'
        '        /*corner_radius=*/10));\n'
        '    container_label_->SetEnabledTextColors(SK_ColorWHITE);\n\n'
        '    // Override bottom margin of a label right before the container_label_\n'
        '    auto* label_before_container_label =\n'
        '        domain_label_->GetVisible() ? domain_label_.get() : title_label_.get();\n'
        '    auto* upstream_margins =\n'
        '        label_before_container_label->GetProperty(views::kMarginsKey);\n'
        '    CHECK(upstream_margins);\n'
        '    label_before_container_label->SetProperty(\n'
        '        views::kMarginsKey, gfx::Insets(*upstream_margins).set_bottom(0));\n\n'
        '    container_label_->SetVisible(true);\n'
        '  }',
        '#if BUILDFLAG(ENABLE_CONTAINERS)\n'
        '    auto container_card_data = anchor_target->GetContainerCardData();\n'
        '    if (!container_card_data) {\n'
        '      container_label_->SetVisible(false);\n'
        '      container_label_->SetImageModel(views::Button::STATE_NORMAL, {});\n'
        '      container_label_->SetText({});\n'
        '      container_label_->SetBackground(nullptr);\n'
        '      return;\n'
        '    }\n\n'
        '    container_label_->SetImageModel(views::Button::STATE_NORMAL,\n'
        '                                    container_card_data->container_icon);\n'
        '    container_label_->SetText(container_card_data->container_name);\n'
        '    container_label_->SetBackground(views::CreateRoundedRectBackground(\n'
        '        container_card_data->container_background_color,\n'
        '        /*corner_radius=*/10));\n'
        '    container_label_->SetEnabledTextColors(SK_ColorWHITE);\n\n'
        '    // Override bottom margin of a label right before the container_label_\n'
        '    auto* label_before_container_label =\n'
        '        domain_label_->GetVisible() ? domain_label_.get() : title_label_.get();\n'
        '    auto* upstream_margins =\n'
        '        label_before_container_label->GetProperty(views::kMarginsKey);\n'
        '    CHECK(upstream_margins);\n'
        '    label_before_container_label->SetProperty(\n'
        '        views::kMarginsKey, gfx::Insets(*upstream_margins).set_bottom(0));\n\n'
        '    container_label_->SetVisible(true);\n'
        '#else\n'
        '    container_label_->SetVisible(false);\n'
        '#endif\n'
        '  }',
        dry_run=dry_run,
        required=False,
    )

    # 13. Disable outdated-build popup in upgrade_notification_controller.cc
    upgrade_notif_cc = (
        brave_dir.parent
        / "chrome"
        / "browser"
        / "ui"
        / "views"
        / "upgrade_notification_controller.cc"
    )
    replace_once(
        upgrade_notif_cc,
        "void UpgradeNotificationController::OnOutdatedInstall() {\n"
        "  ShowOutdatedUpgradeBubble(&browser_.get(), &browser_.get(), true);\n"
        "}\n\n"
        "void UpgradeNotificationController::OnOutdatedInstallNoAutoUpdate() {\n"
        "  ShowOutdatedUpgradeBubble(&browser_.get(), &browser_.get(), false);\n"
        "}",
        "void UpgradeNotificationController::OnOutdatedInstall() {}\n\n"
        "void UpgradeNotificationController::OnOutdatedInstallNoAutoUpdate() {}",
        dry_run=dry_run,
        required=False,
    )

    upgrade_detector_cc = (
        brave_dir.parent
        / "chrome"
        / "browser"
        / "upgrade_detector"
        / "upgrade_detector.cc"
    )
    replace_once(
        upgrade_detector_cc,
        "void UpgradeDetector::NotifyOutdatedInstall() {\n"
        "  DCHECK_CALLED_ON_VALID_SEQUENCE(sequence_checker_);\n"
        "  if (observer_list_.empty())\n"
        "    return;\n\n"
        "  for (auto& observer : observer_list_)\n"
        "    observer.OnOutdatedInstall();\n"
        "}\n\n"
        "void UpgradeDetector::NotifyOutdatedInstallNoAutoUpdate() {\n"
        "  DCHECK_CALLED_ON_VALID_SEQUENCE(sequence_checker_);\n"
        "  if (observer_list_.empty())\n"
        "    return;\n\n"
        "  for (auto& observer : observer_list_)\n"
        "    observer.OnOutdatedInstallNoAutoUpdate();\n"
        "}",
        "void UpgradeDetector::NotifyOutdatedInstall() {}\n\n"
        "void UpgradeDetector::NotifyOutdatedInstallNoAutoUpdate() {}",
        dry_run=dry_run,
        required=False,
    )

    outdated_bubble_cc = (
        brave_dir.parent
        / "chrome"
        / "browser"
        / "ui"
        / "dialogs"
        / "outdated_upgrade_bubble.cc"
    )
    replace_once(
        outdated_bubble_cc,
        "void ShowOutdatedUpgradeBubble(BrowserWindowInterface* browser,\n"
        "                               content::PageNavigator* page_navigator,\n"
        "                               bool auto_update_enabled) {",
        "void ShowOutdatedUpgradeBubble(BrowserWindowInterface* browser,\n"
        "                               content::PageNavigator* page_navigator,\n"
        "                               bool auto_update_enabled) {\n"
        "  // Velo ships without an updater, so never nag with the Chromium\n"
        "  // \"this build is out of date\" bubble.\n"
        "  return;",
        dry_run=dry_run,
        required=False,
    )

    upgrade_detector_impl_cc = (
        brave_dir.parent
        / "chrome"
        / "browser"
        / "upgrade_detector"
        / "upgrade_detector_impl.cc"
    )
    replace_once(
        upgrade_detector_impl_cc,
        "  if (current_time - build_date_ > kOutdatedBuildAge) {\n"
        "    UpgradeDetected(is_auto_update_enabled_\n"
        "                        ? UPGRADE_NEEDED_OUTDATED_INSTALL\n"
        "                        : UPGRADE_NEEDED_OUTDATED_INSTALL_NO_AU);\n"
        "  }",
        "  if (false && current_time - build_date_ > kOutdatedBuildAge) {\n"
        "    UpgradeDetected(is_auto_update_enabled_\n"
        "                        ? UPGRADE_NEEDED_OUTDATED_INSTALL\n"
        "                        : UPGRADE_NEEDED_OUTDATED_INSTALL_NO_AU);\n"
        "  }",
        dry_run=dry_run,
        required=False,
    )

    # 14. Add lightweight ~/.config/Velo/userContent.css injection in brave_tab_helpers.cc
    brave_tab_helpers_cc = brave_dir / "browser" / "brave_tab_helpers.cc"
    replace_once(
        brave_tab_helpers_cc,
        "\n"
        "#include \"base/command_line.h\"\n"
        "#include \"base/feature_list.h\"\n"
        "#include \"brave/browser/brave_browser_process.h\"\n"
        "#include \"brave/browser/brave_shields/brave_shields_web_contents_observer.h\"\n"
        "#include \"brave/browser/ephemeral_storage/ephemeral_storage_service_factory.h\"\n"
        "",
        "\n"
        "#include \"base/command_line.h\"\n"
        "#include \"base/feature_list.h\"\n"
        "#include \"base/files/file_path.h\"\n"
        "#include \"base/files/file_util.h\"\n"
        "#include \"base/functional/bind.h\"\n"
        "#include \"base/functional/callback_helpers.h\"\n"
        "#include \"base/json/json_writer.h\"\n"
        "#include \"base/memory/weak_ptr.h\"\n"
        "#include \"base/strings/utf_string_conversions.h\"\n"
        "#include \"base/task/thread_pool.h\"\n"
        "#include \"base/values.h\"\n"
        "#include \"content/public/browser/render_frame_host.h\"\n"
        "#include \"content/public/browser/web_contents_observer.h\"\n"
        "#include \"content/public/browser/web_contents_user_data.h\"\n"
        "#include \"brave/browser/brave_browser_process.h\"\n"
        "#include \"brave/browser/brave_shields/brave_shields_web_contents_observer.h\"\n"
        "#include \"brave/browser/ephemeral_storage/ephemeral_storage_service_factory.h\"\n"
        "",
        dry_run=dry_run,
        required=False,
    )
    replace_once(
        brave_tab_helpers_cc,
        "\n"
        "namespace brave {\n"
        "\n"
        "void AttachTabHelpers(content::WebContents* web_contents) {\n"
        "  // If your TabHelper is related to privacy consider whether it belongs in this\n"
        "  // method, so it can also be attached to background WebContents.\n"
        "  AttachPrivacySensitiveTabHelpers(web_contents);\n"
        "}\n"
        "\n"
        "void AttachPrivacySensitiveTabHelpers(content::WebContents* web_contents) {\n"
        "",
        "\n"
        "namespace brave {\n"
        "\n"
        "namespace {\n"
        "\n"
        "class VeloUserCssObserver\n"
        "    : public content::WebContentsObserver,\n"
        "      public content::WebContentsUserData<VeloUserCssObserver> {\n"
        " public:\n"
        "  explicit VeloUserCssObserver(content::WebContents* web_contents)\n"
        "      : content::WebContentsObserver(web_contents),\n"
        "        content::WebContentsUserData<VeloUserCssObserver>(*web_contents) {}\n"
        "\n"
        "  void DOMContentLoaded(content::RenderFrameHost* render_frame_host) override {\n"
        "    if (!render_frame_host->IsInPrimaryMainFrame()) {\n"
        "      return;\n"
        "    }\n"
        "    base::ThreadPool::PostTaskAndReplyWithResult(\n"
        "        FROM_HERE, {base::MayBlock(), base::TaskPriority::USER_VISIBLE},\n"
        "        base::BindOnce([]() -> std::string {\n"
        "          base::FilePath css_path =\n"
        "              base::GetHomeDir().Append(\".config/Velo/userContent.css\");\n"
        "          std::string css;\n"
        "          if (!base::ReadFileToString(css_path, &css)) {\n"
        "            return {};\n"
        "          }\n"
        "          return css;\n"
        "        }),\n"
        "        base::BindOnce(&VeloUserCssObserver::InjectCss,\n"
        "                       weak_factory_.GetWeakPtr(),\n"
        "                       render_frame_host->GetGlobalId()));\n"
        "  }\n"
        "\n"
        "  void InjectCss(content::GlobalRenderFrameHostId rfh_id, std::string css) {\n"
        "    if (css.empty()) {\n"
        "      return;\n"
        "    }\n"
        "    auto* rfh = content::RenderFrameHost::FromID(rfh_id);\n"
        "    if (!rfh || !rfh->IsRenderFrameLive()) {\n"
        "      return;\n"
        "    }\n"
        "    std::optional<std::string> json_css = base::WriteJson(base::Value(css));\n"
        "    if (!json_css) {\n"
        "      return;\n"
        "    }\n"
        "    rfh->ExecuteJavaScriptInIsolatedWorld(\n"
        "        base::UTF8ToUTF16(\n"
        "            \"(() => { let s = document.getElementById('velo-user-css'); \"\n"
        "            \"if (!s) { s = document.createElement('style'); s.id = 'velo-user-css'; \"\n"
        "            \"(document.head || document.documentElement).appendChild(s); } \"\n"
        "            \"s.textContent = \" + *json_css + \"; })()\"),\n"
        "        base::DoNothing(), ISOLATED_WORLD_ID_CHROME_INTERNAL);\n"
        "  }\n"
        "\n"
        "  base::WeakPtrFactory<VeloUserCssObserver> weak_factory_{this};\n"
        "  WEB_CONTENTS_USER_DATA_KEY_DECL();\n"
        "};\n"
        "\n"
        "WEB_CONTENTS_USER_DATA_KEY_IMPL(VeloUserCssObserver);\n"
        "\n"
        "}  // namespace\n"
        "\n"
        "void AttachTabHelpers(content::WebContents* web_contents) {\n"
        "  // If your TabHelper is related to privacy consider whether it belongs in this\n"
        "  // method, so it can also be attached to background WebContents.\n"
        "  AttachPrivacySensitiveTabHelpers(web_contents);\n"
        "  VeloUserCssObserver::CreateForWebContents(web_contents);\n"
        "}\n"
        "\n"
        "void AttachPrivacySensitiveTabHelpers(content::WebContents* web_contents) {\n"
        "",
        dry_run=dry_run,
        required=False,
    )

    # 15. Keep ad blocking working without Brave's component servers
    #
    # Without a Brave services key go-updater.brave.com rejects the component
    # requests, so Brave's filter-list catalog never loads. VELO_ADBLOCK_PATCHES
    # removes the gate that waits for that catalog, seeds default filter-list
    # subscriptions, and makes first run load the bundled copies of those lists
    # from resources/filter-lists (installed next to the binary) so that ads are
    # blocked on the first page load instead of after the first download.

    for rel_path, old, new in VELO_ADBLOCK_PATCHES:
        replace_once(
            brave_dir / rel_path,
            old,
            new,
            dry_run=dry_run,
            required=False,
        )

    print("Velo customization step completed.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply Velo fork overlay to brave-core.")
    parser.add_argument(
        "--brave-dir",
        type=Path,
        default=ROOT_DIR / "src" / "brave",
        help="Path to brave-core checkout (default: src/brave)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned changes without modifying files.",
    )
    args = parser.parse_args()

    try:
        apply_velo(args.brave_dir.resolve(), dry_run=args.dry_run)
    except Exception as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
