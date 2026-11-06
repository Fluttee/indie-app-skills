# Adds a Share extension target to a Flutter app's Runner.xcodeproj.
# Run: GEM_HOME=<cocoapods libexec> ruby add_extension.rb ios/Runner.xcodeproj
# Then restore the FlutterGeneratedPluginSwiftPackage comment (see SKILL.md).
require "xcodeproj"
path = ARGV[0]
p = Xcodeproj::Project.open(path)
abort "already there" if p.targets.any? { |t| t.name == "ShareExtension" }
runner = p.targets.find { |t| t.name == "Runner" }
tests = p.targets.find { |t| t.name == "RunnerTests" }

p.build_configurations.each { |c| c.build_settings["APP_GROUP_ID"] = "group.<bundle id>" }

ext = p.new_target(:app_extension, "ShareExtension", :ios, "15.0", nil, :swift)
debug_xc = p.files.find { |f| f.path == "Flutter/Debug.xcconfig" } || abort("no Debug.xcconfig")
release_xc = p.files.find { |f| f.path == "Flutter/Release.xcconfig" } || abort("no Release.xcconfig")
unless ext.build_configurations.any? { |c| c.name == "Profile" }
  ext.add_build_configuration("Profile", :release)
end
ext.build_configurations.each do |c|
  c.base_configuration_reference = c.name == "Debug" ? debug_xc : release_xc
  s = c.build_settings
  %w[IPHONEOS_DEPLOYMENT_TARGET SDKROOT CLANG_ENABLE_OBJC_WEAK].each { |k| s.delete(k) } # the project sets them
  s["SWIFT_OPTIMIZATION_LEVEL"] = "-Onone" if c.name == "Debug"
  s["APPLICATION_EXTENSION_API_ONLY"] = "YES"
  s["CODE_SIGN_ENTITLEMENTS"] = "ShareExtension/ShareExtension.entitlements"
  s["CODE_SIGN_STYLE"] = "Automatic"
  s["CURRENT_PROJECT_VERSION"] = "$(FLUTTER_BUILD_NUMBER)"
  s["DEVELOPMENT_TEAM"] = "<TEAM_ID>"
  s["GENERATE_INFOPLIST_FILE"] = "NO"
  s["INFOPLIST_FILE"] = "ShareExtension/Info.plist"
  s["LD_RUNPATH_SEARCH_PATHS"] = ["$(inherited)", "@executable_path/Frameworks", "@executable_path/../../Frameworks"]
  s["MARKETING_VERSION"] = "$(FLUTTER_BUILD_NAME)"
  s["PRODUCT_BUNDLE_IDENTIFIER"] = "<bundle id>.ShareExtension"
  s["PRODUCT_NAME"] = "$(TARGET_NAME)"
  s["SKIP_INSTALL"] = "YES"
  s["SWIFT_VERSION"] = "5.0"
  s["TARGETED_DEVICE_FAMILY"] = "1,2"
end

group = p.main_group.new_group("ShareExtension", "ShareExtension")
vc = group.new_file("ShareViewController.swift")
group.new_file("Info.plist")
group.new_file("ShareExtension.entitlements")
# Swift shared with the app's unit tests: a "Shared" group at ios/Shared.
shared = p.main_group.children.find { |g| g.display_name == "Shared" } ||
  p.main_group.new_group("Shared", "Shared")
common = ["<SharedFile>.swift"].map { |name| shared.new_file(name) }
ext.add_file_references([vc] + common)
tests.add_file_references(common)

embed = runner.new_copy_files_build_phase("Embed Foundation Extensions")
embed.symbol_dst_subfolder_spec = :plug_ins
bf = embed.add_file_reference(ext.product_reference, true)
bf.settings = { "ATTRIBUTES" => ["RemoveHeadersOnCopy"] }
# Before Thin Binary, or Flutter's build has a cycle.
runner.build_phases.delete(embed)
thin = runner.build_phases.index { |b| b.display_name == "Thin Binary" }
runner.build_phases.insert(thin, embed)
runner.add_dependency(ext)
# new_target links Foundation by an SDK path; Swift does not need it.
ext.frameworks_build_phase.files.dup.each { |f| ref = f.file_ref; f.remove_from_project; ref.remove_from_project }
p.main_group.children.select { |g| g.display_name == "Frameworks" && g.is_a?(Xcodeproj::Project::Object::PBXGroup) }.each { |g| g.recursive_children.each(&:remove_from_project); g.remove_from_project }
p.save
