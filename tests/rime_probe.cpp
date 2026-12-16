// Real librime probe harness for zhuyin_t9 tests (C API, same engine as Zhongzhou Goose).
#include <rime_api.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

static RimeApi* api = nullptr;
static RimeSessionId session = 0;
static std::string g_commit;

static void print_utf8_escaped(const char* s) {
  if (!s) return;
  std::cout << s;
}

static void print_tabs() {
  if (!api->get_input_tabs) { std::cout << " TABS[no-api]"; return; }
  char** labels = nullptr; size_t* spans = nullptr; int* sources = nullptr; size_t count = 0;
  if (!api->get_input_tabs(session, 0, &labels, &spans, &sources, &count)) {
    std::cout << " TABS[]";
    return;
  }
  std::cout << " TABS[";
  for (size_t i = 0; i < count; ++i) {
    if (i) std::cout << " | ";
    std::cout << (labels[i] ? labels[i] : "") << ":" << spans[i] << ":" << sources[i];
  }
  std::cout << "]";
  api->free_input_tabs(labels, spans, sources, count);
}

static void print_state(const char* tag) {
  RIME_STRUCT(RimeContext, ctx);
  if (!api->get_context(session, &ctx)) {
    std::cout << "[" << tag << "] get_context failed\n";
    return;
  }
  const char* in = api->get_input(session);
  std::cout << "[" << tag << "] input=\"" << (in ? in : "") << "\"";
  std::cout << " preedit=\"" << (ctx.composition.preedit ? ctx.composition.preedit : "") << "\"";

  std::cout << " cands=" << ctx.menu.num_candidates;
  std::cout << " page=" << ctx.menu.page_no << "/" << ctx.menu.page_size;
  std::cout << "\n  candidates:";
  for (int i = 0; i < ctx.menu.num_candidates; ++i) {
    std::cout << " [" << i << "]" << ctx.menu.candidates[i].text;
    if (ctx.menu.candidates[i].comment && ctx.menu.candidates[i].comment[0])
      std::cout << "{" << ctx.menu.candidates[i].comment << "}";
  }
  std::cout << "\n";
  print_tabs();
  std::cout << "\n";
  api->free_context(&ctx);
}

static void drain_commit(const char* tag) {
  RIME_STRUCT(RimeCommit, commit);
  if (api->get_commit(session, &commit)) {
    std::cout << "[" << tag << "] COMMIT=\"" << (commit.text ? commit.text : "") << "\"\n";
    api->free_commit(&commit);
  }
}

static int key_sym(const std::string& name) {
  if (name == "F12") return 0xffc9;
  if (name == "space") return 0x20;
  if (name == "Return") return 0xff0d;
  if (name == "BackSpace") return 0xff08;
  if (name == "Escape") return 0xff1b;
  if (name == "Tab") return 0xff09;
  if (name == "Down") return 0xff54;
  if (name == "Up") return 0xff52;
  if (name == "Right") return 0xff53;
  if (name == "Left") return 0xff51;
  if (name == "Page_Down") return 0xff56;
  if (name == "Page_Up") return 0xff55;
  if (name.size() == 1) return (unsigned char)name[0];
  return -1;
}

static void do_key(const std::string& name, bool verbose) {
  int sym = key_sym(name);
  if (sym < 0) { std::cout << "unknown key: " << name << "\n"; return; }
  bool ok = api->process_key(session, sym, 0);
  if (!verbose) return;
  RIME_STRUCT(RimeContext, ctx);
  std::string input, preedit;
  if (api->get_context(session, &ctx)) {
    const char* in = api->get_input(session);
    input = in ? in : "";
    preedit = ctx.composition.preedit ? ctx.composition.preedit : "";
    api->free_context(&ctx);
  }
  drain_commit(name.c_str());
  print_state(name.c_str());
}

int main(int argc, char** argv) {
  const char* user_dir = argc > 1 ? argv[1] : "/opt/rimebuild/rime-test/user";
  const char* shared_dir = argc > 2 ? argv[2] : "/opt/rimebuild/rime-test/shared";
  RimeTraits traits{};
  traits.data_size = sizeof(RimeTraits);
  traits.shared_data_dir = shared_dir;
  traits.user_data_dir = user_dir;
  traits.app_name = "rime.zhuyin_probe";
  traits.min_log_level = 2;
  traits.log_dir = user_dir;
  api = rime_get_api();
  api->setup(&traits);
  api->initialize(&traits);
  api->start_maintenance(True);
  api->join_maintenance_thread();
  session = api->create_session();
  if (!session) { std::cout << "create_session failed\n"; return 2; }
  if (!api->select_schema(session, "zhuyin_t9")) { std::cout << "select_schema failed\n"; return 3; }
  api->set_option(session, "zh_hans", true);
  char schema_buf[256] = {0};
  if (api->get_current_schema) api->get_current_schema(session, schema_buf, sizeof(schema_buf));
  std::cout << "SCHEMA=" << schema_buf << "\n";

  std::string line;
  while (std::getline(std::cin, line)) {
    if (line.empty() || line[0] == '#') continue;
    std::istringstream iss(line);
    std::string cmd; iss >> cmd;
    if (cmd == "type") {
      std::string keys; iss >> keys;
      for (char c : keys) {
        std::string k(1, c);
        do_key(k, true);
      }
    } else if (cmd == "key") {
      std::string name; iss >> name;
      do_key(name, true);
    } else if (cmd == "quiettype") {
      std::string keys; iss >> keys;
      for (char c : keys) do_key(std::string(1, c), false);
    } else if (cmd == "quietkey") {
      std::string name; iss >> name;
      do_key(name, false);
    } else if (cmd == "state") {
      print_state("state");
    } else if (cmd == "all") {
      RimeCandidateListIterator it{};
      std::cout << "[all] ";
      int n = 0;
      if (api->candidate_list_begin(session, &it)) {
        while (api->candidate_list_next(&it)) {
          std::cout << (n ? " | " : "") << (it.candidate.text ? it.candidate.text : "");
          if (it.candidate.comment && it.candidate.comment[0]) std::cout << "{" << it.candidate.comment << "}";
          ++n;
        }
        api->candidate_list_end(&it);
      }
      std::cout << " (total=" << n << ")\n";
    } else if (cmd == "pick") {
      int idx = 0; iss >> idx;
      bool ok = api->select_candidate_on_current_page(session, idx);
      std::cout << "[pick " << idx << "] ok=" << ok << "\n";
      drain_commit("pick");
      print_state("after-pick");
    } else if (cmd == "commit") {
      drain_commit("commit");
    } else if (cmd == "clear") {
      api->clear_composition(session);
      print_state("clear");
    } else if (cmd == "cleartabs") {
      if (api->clear_tabs) api->clear_tabs(session);
      print_state("cleartabs");
    } else if (cmd == "tab") {
      std::string label; size_t span = 0;
      iss >> label >> span;
      bool ok = api->select_tab ? api->select_tab(session, 0, label.c_str(), span) : false;
      std::cout << "[tab " << label << ":" << span << "] ok=" << ok << "\n";
      print_state("after-tab");
    } else if (cmd == "eval") {
      // dump all candidates across pages by scrolling? just current page
      print_state("eval");
      drain_commit("eval");
    } else if (cmd == "option") {
      std::string name; int val = 1; iss >> name >> val;
      api->set_option(session, name.c_str(), val != 0);
    } else if (cmd == "mark") {
      std::string name; iss >> name;
      std::cout << "=== MARK " << name << " ===\n";
    } else if (cmd == "quit") {
      break;
    }
  }
  api->destroy_session(session);
  api->finalize();
  return 0;
}
