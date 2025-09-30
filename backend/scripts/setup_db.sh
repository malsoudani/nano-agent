#!/bin/sh

psql -d postgres -c "create role nano-agent login password 'dev1';"
psql -d postgres -c "ALTER USER nano-agent WITH SUPERUSER;"
createdb -O nano-agent -E UTF8 -T template1 nano-agent