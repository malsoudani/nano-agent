#!/bin/sh

dropdb -U nano-agent nano-agent
createdb -O nano-agent -E UTF8 -T template1 nano-agent