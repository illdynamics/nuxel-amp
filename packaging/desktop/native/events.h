#pragma once
#include <mutex>
#include <deque>
#include <utility>
#include <cmath>
static std::mutex event_mutex;
static std::deque<std::pair<int,double>> events;
static bool accepting=false;
static void enable_events(bool on) { std::lock_guard<std::mutex> l(event_mutex); accepting=on; events.clear(); }
static void enqueue(int command,double value=0) { std::lock_guard<std::mutex> l(event_mutex); if(accepting && events.size()<64) events.emplace_back(command,value); }
static int pop_event(double* value) { std::lock_guard<std::mutex> l(event_mutex); if(events.empty()) return 0; auto e=events.front();events.pop_front();*value=e.second;return e.first; }
// ABI: 1 play, 2 pause, 3 toggle, 4 stop, 5 next, 6 previous, 7 seek seconds.
