### Build and Test Quick Reference

Clearly document this project's build entry point and environment prerequisites: the minimal steps to complete a full build with a single command, how to switch between debug and release configurations, environment variables or toolchains that must be set in advance, and the unified entry points and common filter arguments for unit tests and integration tests. The goal is that someone can build the code and run the tests by reading only this section.

### Architecture Overview

Describe the code's layering and main modules: what the business layer, protocol layer, and platform layer are each responsible for and how the directories correspond to them, what the entry file and startup order are, and through which layer platform differences are abstracted and isolated. Draw the main data flow from collection to reporting, and the places that need to be implemented and registered when adding a new platform.

### Hard Constraints Most Easily Violated

List the rules in this project that are most easily violated without noticing and have the most serious consequences, and explain the reason for each in one sentence: for example, allocating memory during static initialization is prohibited, platform branches must not appear in the business layer, task priority directions are opposite on different real-time operating systems, diagnostic and read-only interfaces must not acquire blocking business locks, log formatting must not use certain standard placeholders, etc. Write only the items that actually apply to this project, and point to the more detailed specifications or review documents.
