import React, { useState, useEffect } from 'react';
import {
  Box,
  VStack,
  HStack,
  Text,
  Checkbox,
  Button,
  Input,
  IconButton,
  Badge,
  Heading,
  useColorModeValue,
  useToast,
  Progress,
  Stat,
  StatLabel,
  StatNumber,
  StatHelpText,
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalFooter,
  ModalBody,
  ModalCloseButton,
  useDisclosure,
  FormControl,
  FormLabel,
  Textarea,
  Divider,
  Flex,
  Spacer,
} from '@chakra-ui/react';
import { AddIcon, DeleteIcon, CheckIcon, CloseIcon } from '@chakra-ui/icons';
import { habitService } from '../services/api';

const HabitTracker = ({ habits, onHabitsChange }) => {
  const [localHabits, setLocalHabits] = useState([]);
  const [newHabitTitle, setNewHabitTitle] = useState('');
  const [newHabitDescription, setNewHabitDescription] = useState('');
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [loading, setLoading] = useState({});
  const { isOpen, onOpen, onClose } = useDisclosure();
  const toast = useToast();

  const bgColor = useColorModeValue('white', 'gray.700');
  const borderColor = useColorModeValue('gray.200', 'gray.600');
  const completedBg = useColorModeValue('green.50', 'green.900');
  const textColor = useColorModeValue('gray.700', 'gray.200');

  useEffect(() => {
    setLocalHabits(habits);
  }, [habits]);

  const completedCount = localHabits.filter(h => h.is_completed_today).length;
  const completionPercentage = localHabits.length > 0
    ? Math.round((completedCount / localHabits.length) * 100)
    : 0;

  const handleToggleHabit = async (habitId, isCurrentlyCompleted) => {
    setLoading(prev => ({ ...prev, [habitId]: true }));
    try {
      if (isCurrentlyCompleted) {
        await habitService.unmarkHabitComplete(habitId, selectedDate);
        toast({
          title: 'Habit unmarked',
          status: 'info',
          duration: 2000,
          isClosable: true,
        });
      } else {
        await habitService.markHabitComplete(habitId, null, selectedDate);
        toast({
          title: 'Great job!',
          description: 'Habit marked as complete',
          status: 'success',
          duration: 2000,
          isClosable: true,
        });
      }
      onHabitsChange();
    } catch (error) {
      toast({
        title: 'Error updating habit',
        description: error.response?.data?.detail || error.message,
        status: 'error',
        duration: 3000,
        isClosable: true,
      });
    } finally {
      setLoading(prev => ({ ...prev, [habitId]: false }));
    }
  };

  const handleCreateHabit = async () => {
    if (!newHabitTitle.trim()) {
      toast({
        title: 'Title required',
        description: 'Please enter a habit title',
        status: 'warning',
        duration: 2000,
        isClosable: true,
      });
      return;
    }

    try {
      await habitService.createHabit({
        title: newHabitTitle,
        description: newHabitDescription || null,
      });
      toast({
        title: 'Habit created',
        description: `"${newHabitTitle}" has been added to your habits`,
        status: 'success',
        duration: 3000,
        isClosable: true,
      });
      setNewHabitTitle('');
      setNewHabitDescription('');
      onClose();
      onHabitsChange();
    } catch (error) {
      toast({
        title: 'Error creating habit',
        description: error.response?.data?.detail || error.message,
        status: 'error',
        duration: 3000,
        isClosable: true,
      });
    }
  };

  const handleDeleteHabit = async (habitId, habitTitle) => {
    if (!window.confirm(`Are you sure you want to stop tracking "${habitTitle}"?`)) {
      return;
    }

    try {
      await habitService.deleteHabit(habitId);
      toast({
        title: 'Habit removed',
        description: `"${habitTitle}" has been deactivated`,
        status: 'info',
        duration: 3000,
        isClosable: true,
      });
      onHabitsChange();
    } catch (error) {
      toast({
        title: 'Error removing habit',
        description: error.response?.data?.detail || error.message,
        status: 'error',
        duration: 3000,
        isClosable: true,
      });
    }
  };

  const formatDateDisplay = (dateString) => {
    const date = new Date(dateString + 'T00:00:00');
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    if (date.toDateString() === today.toDateString()) {
      return "Today";
    }

    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    if (date.toDateString() === yesterday.toDateString()) {
      return "Yesterday";
    }

    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    if (date.toDateString() === tomorrow.toDateString()) {
      return "Tomorrow";
    }

    return date.toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <VStack spacing={4} align="stretch" h="100%">
      <HStack justify="space-between">
        <VStack align="start" spacing={0}>
          <Heading size="md">Daily Habits</Heading>
          <Text fontSize="sm" color={textColor}>
            {formatDateDisplay(selectedDate)}
          </Text>
        </VStack>
        <Button
          leftIcon={<AddIcon />}
          colorScheme="blue"
          size="sm"
          onClick={onOpen}
        >
          New Habit
        </Button>
      </HStack>

      <HStack spacing={4}>
        <Input
          type="date"
          value={selectedDate}
          onChange={(e) => {
            setSelectedDate(e.target.value);
            onHabitsChange();
          }}
          size="sm"
          width="auto"
        />
        <Spacer />
        <Stat size="sm" textAlign="center">
          <StatLabel>Completed</StatLabel>
          <StatNumber>{completedCount}/{localHabits.length}</StatNumber>
          <StatHelpText>{completionPercentage}%</StatHelpText>
        </Stat>
      </HStack>

      {localHabits.length > 0 && (
        <Progress
          value={completionPercentage}
          colorScheme="green"
          size="sm"
          borderRadius="md"
        />
      )}

      <VStack
        spacing={2}
        align="stretch"
        flex="1"
        overflowY="auto"
        css={{
          '&::-webkit-scrollbar': {
            width: '4px',
          },
          '&::-webkit-scrollbar-track': {
            width: '6px',
          },
          '&::-webkit-scrollbar-thumb': {
            background: '#718096',
            borderRadius: '24px',
          },
        }}
      >
        {localHabits.length === 0 ? (
          <Box textAlign="center" py={8}>
            <Text color={textColor}>
              No habits tracked yet. Create your first habit!
            </Text>
          </Box>
        ) : (
          localHabits.map((habit) => (
            <Box
              key={habit.id}
              p={3}
              bg={habit.is_completed_today ? completedBg : bgColor}
              borderRadius="md"
              borderWidth="1px"
              borderColor={borderColor}
              transition="all 0.2s"
              _hover={{
                transform: 'translateY(-1px)',
                shadow: 'md',
              }}
            >
              <HStack justify="space-between">
                <HStack flex="1">
                  <Checkbox
                    isChecked={habit.is_completed_today}
                    onChange={() => handleToggleHabit(habit.id, habit.is_completed_today)}
                    isDisabled={loading[habit.id]}
                    colorScheme="green"
                    size="lg"
                  />
                  <VStack align="start" spacing={0} flex="1">
                    <Text
                      fontWeight="medium"
                      textDecoration={habit.is_completed_today ? 'line-through' : 'none'}
                      color={habit.is_completed_today ? 'gray.500' : textColor}
                    >
                      {habit.title}
                    </Text>
                    {habit.description && (
                      <Text fontSize="xs" color="gray.500">
                        {habit.description}
                      </Text>
                    )}
                  </VStack>
                </HStack>
                <IconButton
                  icon={<DeleteIcon />}
                  size="sm"
                  variant="ghost"
                  colorScheme="red"
                  onClick={() => handleDeleteHabit(habit.id, habit.title)}
                  aria-label="Delete habit"
                />
              </HStack>
              {habit.is_completed_today && (
                <Badge colorScheme="green" mt={2}>
                  <CheckIcon mr={1} />
                  Completed
                </Badge>
              )}
            </Box>
          ))
        )}
      </VStack>

      <Modal isOpen={isOpen} onClose={onClose}>
        <ModalOverlay />
        <ModalContent>
          <ModalHeader>Create New Habit</ModalHeader>
          <ModalCloseButton />
          <ModalBody>
            <VStack spacing={4}>
              <FormControl isRequired>
                <FormLabel>Habit Title</FormLabel>
                <Input
                  value={newHabitTitle}
                  onChange={(e) => setNewHabitTitle(e.target.value)}
                  placeholder="e.g., Meditate for 10 minutes"
                  autoFocus
                />
              </FormControl>
              <FormControl>
                <FormLabel>Description (Optional)</FormLabel>
                <Textarea
                  value={newHabitDescription}
                  onChange={(e) => setNewHabitDescription(e.target.value)}
                  placeholder="Add any notes or details about this habit"
                  rows={3}
                />
              </FormControl>
            </VStack>
          </ModalBody>
          <ModalFooter>
            <Button variant="ghost" mr={3} onClick={onClose}>
              Cancel
            </Button>
            <Button colorScheme="blue" onClick={handleCreateHabit}>
              Create Habit
            </Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </VStack>
  );
};

export default HabitTracker;