import React, { useState, useEffect } from 'react';
import {
  Box,
  Flex,
  Heading,
  Tab,
  TabList,
  TabPanel,
  TabPanels,
  Tabs,
  useColorModeValue,
  VStack,
  HStack,
  Container,
  Button,
  useToast
} from '@chakra-ui/react';
import { DownloadIcon } from '@chakra-ui/icons';
import CalendarView from './components/CalendarView';
import Chatbot from './components/Chatbot';
import HabitTracker from './components/HabitTracker';
import { eventService, habitService } from './services/api';

function App() {
  const [events, setEvents] = useState([]);
  const [habits, setHabits] = useState([]);
  const [loading, setLoading] = useState(true);
  const toast = useToast();

  const bgColor = '#000';
  const cardBg = '#111';

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [eventsData, habitsData] = await Promise.all([
        eventService.getEvents(),
        habitService.getHabits()
      ]);
      setEvents(eventsData);
      setHabits(habitsData);
    } catch (error) {
      toast({
        title: 'Error fetching data',
        description: error.message,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
    } finally {
      setLoading(false);
    }
  };

  const handleExportCalendar = async () => {
    try {
      await eventService.exportToICS();
      toast({
        title: 'Calendar exported',
        description: 'Your calendar has been downloaded as an ICS file',
        status: 'success',
        duration: 3000,
        isClosable: true,
      });
    } catch (error) {
      toast({
        title: 'Export failed',
        description: error.message,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
    }
  };

  const refreshEvents = async () => {
    try {
      const eventsData = await eventService.getEvents();
      setEvents(eventsData);
    } catch (error) {
      console.error('Error refreshing events:', error);
    }
  };

  const refreshHabits = async () => {
    try {
      const habitsData = await habitService.getHabits();
      setHabits(habitsData);
    } catch (error) {
      console.error('Error refreshing habits:', error);
    }
  };

  return (
    <Box minH="100vh" bg={bgColor}>
      <Container maxW="container.2xl" py={4}>
        <VStack spacing={4} align="stretch">
          <Flex justify="space-between" align="center" borderBottom="1px solid #333" pb={4}>
            <Heading size="xl" color="white" letterSpacing="wider">
              CHRONOS
            </Heading>
            <Button
              leftIcon={<DownloadIcon />}
              color="white"
              variant="outline"
              borderColor="white"
              borderWidth="1px"
              _hover={{ bg: 'white', color: 'black' }}
              onClick={handleExportCalendar}
            >
              Export Calendar
            </Button>
          </Flex>

          <HStack spacing={4} align="stretch" h="calc(100vh - 120px)">
            <Box flex="2" bg={cardBg} border="1px solid #333" borderRadius="lg" p={4}>
              <Tabs variant="enclosed" h="100%" colorScheme="gray">
                <TabList>
                  <Tab>Calendar</Tab>
                  <Tab>Habits</Tab>
                </TabList>
                <TabPanels h="calc(100% - 48px)">
                  <TabPanel h="100%" p={2}>
                    <CalendarView events={events} onEventsChange={refreshEvents} />
                  </TabPanel>
                  <TabPanel h="100%" p={2}>
                    <HabitTracker habits={habits} onHabitsChange={refreshHabits} />
                  </TabPanel>
                </TabPanels>
              </Tabs>
            </Box>

            <Box flex="1" bg={cardBg} border="1px solid #333" borderRadius="lg" p={4}>
              <Chatbot
                onEventsUpdate={refreshEvents}
                onHabitsUpdate={refreshHabits}
              />
            </Box>
          </HStack>
        </VStack>
      </Container>
    </Box>
  );
}

export default App;