import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  VStack,
  HStack,
  Input,
  Button,
  Text,
  Heading,
  useColorModeValue,
  Spinner,
  Avatar,
  Flex,
  InputGroup,
  InputRightElement,
  IconButton,
} from '@chakra-ui/react';
import { ArrowForwardIcon, ChatIcon } from '@chakra-ui/icons';
import { chatService } from '../services/api';

const Chatbot = ({ onEventsUpdate, onHabitsUpdate }) => {
  const [messages, setMessages] = useState([
    {
      type: 'bot',
      content: "Hi! I'm Chronos, your intelligent scheduling assistant. I can help you manage your calendar and track your daily habits. Try asking me to schedule an event, create a habit, or find time for a task!",
    },
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const bgColor = useColorModeValue('gray.50', 'gray.800');
  const messageBgUser = useColorModeValue('blue.100', 'blue.700');
  const messageBgBot = useColorModeValue('gray.100', 'gray.700');
  const textColor = useColorModeValue('gray.800', 'white');

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = inputMessage;
    setInputMessage('');
    setMessages(prev => [...prev, { type: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      const response = await chatService.sendMessage(userMessage);

      setMessages(prev => [...prev, { type: 'bot', content: response.response }]);

      if (response.action_performed) {
        if (response.action_performed.includes('event')) {
          onEventsUpdate();
        }
        if (response.action_performed.includes('habit')) {
          onHabitsUpdate();
        }
      }
    } catch (error) {
      setMessages(prev => [...prev, {
        type: 'bot',
        content: 'I encountered an error processing your request. Please try again.',
      }]);
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const exampleCommands = [
    "Schedule a meeting tomorrow at 3pm",
    "Add gym every Monday and Wednesday at 6am",
    "Create a habit: Read for 30 minutes",
    "I finished my meditation today",
    "Find 2 hours for studying this week",
    "What's on my calendar tomorrow?",
  ];

  return (
    <VStack h="100%" spacing={0}>
      <HStack w="100%" mb={3} justify="space-between">
        <HStack>
          <ChatIcon color="blue.500" />
          <Heading size="md">Chat Assistant</Heading>
        </HStack>
      </HStack>

      <Box
        flex="1"
        w="100%"
        bg={bgColor}
        borderRadius="lg"
        p={4}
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
        <VStack spacing={3} align="stretch">
          {messages.map((message, index) => (
            <Flex
              key={index}
              justify={message.type === 'user' ? 'flex-end' : 'flex-start'}
            >
              <HStack
                maxW="85%"
                bg={message.type === 'user' ? messageBgUser : messageBgBot}
                px={4}
                py={2}
                borderRadius="lg"
                spacing={2}
              >
                {message.type === 'bot' && (
                  <Avatar size="xs" name="Chronos" bg="blue.500" color="white" />
                )}
                <Text color={textColor} whiteSpace="pre-wrap">
                  {message.content}
                </Text>
                {message.type === 'user' && (
                  <Avatar size="xs" name="User" bg="gray.500" />
                )}
              </HStack>
            </Flex>
          ))}
          {isLoading && (
            <Flex justify="flex-start">
              <HStack bg={messageBgBot} px={4} py={2} borderRadius="lg">
                <Avatar size="xs" name="Chronos" bg="blue.500" color="white" />
                <Spinner size="sm" color="blue.500" />
              </HStack>
            </Flex>
          )}
          <div ref={messagesEndRef} />
        </VStack>
      </Box>

      {messages.length === 1 && (
        <Box w="100%" mt={3}>
          <Text fontSize="xs" color="gray.500" mb={2}>
            Try these example commands:
          </Text>
          <VStack spacing={1} align="stretch">
            {exampleCommands.slice(0, 3).map((cmd, index) => (
              <Text
                key={index}
                fontSize="xs"
                color="blue.500"
                cursor="pointer"
                _hover={{ textDecoration: 'underline' }}
                onClick={() => setInputMessage(cmd)}
              >
                "{cmd}"
              </Text>
            ))}
          </VStack>
        </Box>
      )}

      <InputGroup mt={4}>
        <Input
          ref={inputRef}
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Type your message... (e.g., 'Schedule a meeting tomorrow at 2pm')"
          size="md"
          isDisabled={isLoading}
          pr="4.5rem"
        />
        <InputRightElement width="4.5rem">
          <IconButton
            h="1.75rem"
            size="sm"
            colorScheme="blue"
            icon={<ArrowForwardIcon />}
            onClick={handleSendMessage}
            isLoading={isLoading}
            isDisabled={!inputMessage.trim()}
            aria-label="Send message"
          />
        </InputRightElement>
      </InputGroup>
    </VStack>
  );
};

export default Chatbot;