# frozen_string_literal: true

require "minitest/autorun"
require "yaml"
require "tmpdir"
require "fileutils"
require "json"

class ReleasePublishingTest < Minitest::Test
  def test_sbom_rejects_mislabeled_packages_before_replacing_artifact
    script = File.expand_path("scripts/generate-sbom.sh")
    Dir.mktmpdir do |dir|
      Dir.chdir(dir) do
        File.write("Cargo.toml", "version = \"2.3.0\"\n")
        File.write("cargo", <<~SH)
          #!/bin/sh
          test "$*" = "sbom --cargo-package openbao-sdk --output-format cyclone_dx_json_1_5" || exit 1
          cat fixture.json
        SH
        File.chmod(0o700, "cargo")
        artifact = "target/sbom/openbao-sdk.cdx.json"
        component = {"name" => "openbao-sdk", "components" => [{"name" => "openbao-sdk", "version" => "2.3.0"}]}
        write = -> { File.write("fixture.json", JSON.generate({"metadata" => {"component" => component}})) }
        generate = -> { system({"PATH" => dir + ":" + ENV.fetch("PATH")}, "sh", script, out: File::NULL) }
        write.call
        assert generate.call
        expected = File.read(artifact)
        File.write("fixture.json", "")
        refute generate.call
        component["name"] = "openbao"
        write.call
        refute generate.call
        component["name"] = "openbao-sdk"
        component["components"].first["name"] = "openbao"
        write.call
        refute generate.call
        component["components"].first.replace({"name" => "openbao-sdk", "version" => "2.2.7"})
        write.call
        refute generate.call
        assert_equal expected, File.read(artifact)
      end
    end
  end

  def test_workflow_trust_boundaries
    flow = YAML.safe_load_file(".github/workflows/publish.yml")
    assert_equal ["workflow_dispatch"], flow.fetch("on").keys
    assert_equal %w[openbao-sdk openbao], flow.dig("on", "workflow_dispatch", "inputs", "package", "options")
    assert_equal({"contents" => "read"}, flow.fetch("permissions"))
    verify, publish = flow.fetch("jobs").values_at("verify", "publish")
    assert_equal "github.repository == 'valkyoth/openbao-sdk' && github.ref_type == 'tag' && github.ref_protected", verify.fetch("if")
    refute verify.key?("permissions")
    assert_equal "verify", publish.fetch("needs")
    assert_equal "crates-io-release", publish.fetch("environment")
    assert_equal({"contents" => "read", "id-token" => "write"}, publish.fetch("permissions"))
    [verify, publish].each do |job|
      steps = job.fetch("steps")
      steps.filter_map { |s| s["uses"] }.each { |action| assert_match(/@[a-f0-9]{40}\z/, action) }
      assert_equal({"ref" => "${{ github.sha }}", "persist-credentials" => false}, steps.first.fetch("with"))
    end
    assert_match(%r{\Arust-lang/crates-io-auth-action@}, publish.fetch("steps")[-2].fetch("uses"))
    last = publish.fetch("steps").last
    assert_equal "${{ steps.auth.outputs.token }}", last.dig("env", "CARGO_REGISTRY_TOKEN")
    assert_match(/cargo publish .*--registry crates-io .* -p "\$PACKAGE"\z/, last.fetch("run"))
  end

  def test_tag_matches_both_manifests
    script = File.expand_path("scripts/check_publish_target.sh")
    Dir.mktmpdir do |dir|
      Dir.chdir(dir) do
        FileUtils.mkdir_p("crates/openbao")
        %w[Cargo.toml crates/openbao/Cargo.toml].each { |p| File.write(p, "version = \"2.3.0\"\n") }
        run = ->(tag, pkg) { system("bash", script, tag, pkg, err: File::NULL) }
        %w[openbao openbao-sdk].each { |pkg| assert run.call("refs/tags/v2.3.0", pkg) }
        refute run.call("refs/heads/v2.3.0", "openbao")
        refute run.call("refs/tags/v2.3.1", "openbao")
        refute run.call("refs/tags/v2.3.0", "other")
        File.write("crates/openbao/Cargo.toml", "version = \"2.3.1\"\n")
        refute run.call("refs/tags/v2.3.0", "openbao")
      end
    end
  end
end
